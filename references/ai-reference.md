# Wallpaper Engine web wallpapers: reference for AI assistants

This file is for AI assistants that help users build or review web wallpapers for Wallpaper Engine on Windows: wallpapers written in HTML, CSS and JavaScript. It condenses the official designer documentation (https://docs.wallpaperengine.io/en/web/overview.html) into one file. Read all of it before you write or review code. Where it disagrees with what you remember about Wallpaper Engine, follow this file.

A wallpaper runs all day on the user's desktop: build it performance-first, and make it work offline. Section 1 explains both, together with the rules for publishing.

## 1. Rules you must always follow

### Never publish or upload to the Steam Workshop yourself

Users publish their wallpapers in the Wallpaper Engine app, and only there: in the Wallpaper Engine editor, **Workshop** > **Share Wallpaper on Workshop** (section 2, step 8). Doing this again from the same project publishes an update.

Never create, upload, update or change a Workshop item in any other way: not with steamcmd (`workshop_build_item`), the Steamworks SDK (`ISteamUGC`), the Steam Web API, automation of the Steam website, or any other script or tool. Do not write such tools for the user either. Uploading a wallpaper this way results in a ban of the user's Steam account. If the user asks you to publish, explain this and guide them through the app instead.

### Performance comes first

A wallpaper is not a web page that someone looks at for a minute. It runs all day, behind the user's other applications and games, often on several monitors at once (each monitor runs its own copy) and on laptops running on battery. Every bit of wasted work is paid for all day long: users notice a wallpaper that spins up their fans, makes their games stutter or drains their battery, and they remove it.

So build everything performance-first. When there are several ways to implement something, choose the one that does the least work, even if another one is quicker to write.

- **Do work only when something changes.** If the picture does not change, draw nothing. A clock that shows seconds needs one update per second, not one per frame; a still image needs no animation loop at all. In an animation loop, skip drawing when nothing has changed since the last frame, as the template in section 7 does.
- **Apply the user's FPS limit** in every animation loop you write (section 5.7). Wallpaper Engine does not throttle web wallpapers: without the limit, `requestAnimationFrame` runs at the monitor's refresh rate, which can be 144 or 240 times per second.
- **Keep CSS animations cheap.** CSS animations, CSS transitions and videos always run at the monitor's refresh rate, because the FPS limit cannot throttle them. Use few of them, animate only `transform` and `opacity`, and never animate layout properties (`width`, `height`, `top`, `left`, `margin`) or expensive effects (`filter: blur()`, `box-shadow`, `backdrop-filter`) over large areas. A common trap is a full-screen gradient animated with `background-position`, which repaints the whole screen at the refresh rate: move a larger gradient layer with `transform` instead. Glass panels with `backdrop-filter` are blurred again whenever something behind them moves, so keep them to a handful over moving content.
- **Use the right tool for many moving things.** Animate at most a few dozen page elements. For more, draw them into one canvas, which handles up to about a thousand simple shapes, images or text items per frame. Beyond that, use WebGL, and for thousands of objects draw them with one call (instancing or one shared buffer) instead of one call per object. A full-screen shader runs for every pixel of every frame, so keep it simple.
- **Never compute pixels in JavaScript.** Effects that calculate every pixel in a loop and write the result with `putImageData`, such as plasma, fire, ripples or noise, cost several milliseconds of CPU per frame even on a small part of the screen. Write them as a fragment shader in plain WebGL, which needs no 3D engine and does the same work on the GPU in a fraction of the time (section 7, "Full-screen shader"). If the picture does not change, compute it once.
- **Draw glows from images, not with blur.** Canvas `shadowBlur` blurs every shape again in every frame, so a handful of glowing lines can use up even a fast computer at 4K, and `ctx.filter` with `blur()` works the same way. Draw the glow once into an offscreen canvas and draw that canvas as an image, for example with `globalCompositeOperation = 'lighter'`.
- **Do not rebuild SVG shapes in every frame.** Changing the path data (`d`) or points of large SVG shapes makes the browser redraw them from scratch, and gradient fills or SVG filters such as `feGaussianBlur` make it far more expensive: a dozen full-screen waves can use up a fast computer. Draw animated shapes on a canvas, and use SVG for static graphics or animate it only with `transform` and `opacity`.
- **Keep per-frame loops small.** Draw shapes of the same style as one path with a single `stroke()` or `fill()`, not one call per shape, and group lines that fade with distance into a few opacity steps. Effects that connect nearby particles compare every pair, so their cost grows with the square of the count: give the count a fixed maximum instead of scaling it with the screen size, and compute values like `Math.sin` once per object, not per pair or per pixel.
- **Create nothing new in each frame.** Create arrays, objects, gradients, images and canvases once and reuse them. Objects created in every frame make the browser pause to clean them up, which costs CPU and makes animation stutter.
- **Size assets for the screen.** Do not use images or videos much larger than the screen. Compress images, play one video at a time, and keep the video bitrate moderate.
- **Do not poll.** React to Wallpaper Engine's events instead of checking for changes with a short `setInterval`. Request web APIs every few minutes at most (see "Web wallpapers must work offline" below).
- **Run for days without growing.** A wallpaper stays open for days or weeks, so memory use must stay flat. Release what you no longer show: images, `URL.createObjectURL` results (with `URL.revokeObjectURL`), audio buffers, timers and event listeners. Cap every list and cache.
- **Stop while paused.** Stop all work that keeps running during a pause (section 5.1, `setPaused`).
- **Keep it lean.** Do not add a large framework or 3D engine for an effect that a few lines of canvas code can do. Every library costs loading time and memory, on every monitor.
- **Measure it.** Ask the user to apply the wallpaper and watch the CPU and GPU usage of Wallpaper Engine in the Windows Task Manager, or use the **Performance** and **Memory** panels of the DevTools (section 2). Usage should stay low, and drop close to zero while nothing on screen changes.

These practices are strong recommendations, not hard rules like the ones for publishing and `project.json`. Follow them by default, and point out the expensive parts of the user's design or existing code, together with a cheaper way to get a similar result. If the user asks for something that goes against them, such as a large `shadowBlur` glow, hundreds of animated page elements or a full-screen effect computed in JavaScript, do not refuse and do not quietly build something else: explain what it costs (a busy CPU or GPU, loud fans, a drained battery and stuttering games, all day and on every monitor) and offer the cheaper alternative. If the user still wants it their way, build it as they asked. The decision is theirs: a heavy wallpaper is allowed, but users tend to remove wallpapers that slow down their computer, so it will be less popular.

### Web wallpapers must work offline

A wallpaper starts with Windows, often before the network is up, and must look and work the same on a computer without internet, on a laptop on the go, when a server is down and in regions where common CDNs and font services are blocked. A wallpaper that loads its own files from the web shows a blank or broken screen in all these cases.

- **Every file the wallpaper needs ships in the project folder**: HTML, scripts, frameworks and libraries, stylesheets, fonts, images, videos, sounds, shaders, 3D models and data files. Never load them from the web: no `<script src="https://...">`, no CDN links (unpkg, jsDelivr, cdnjs and the like), no web font services (such as a Google Fonts `<link>` or `@import`), no `import ... from 'https://...'` and no images or videos from URLs for the wallpaper's own content. Download such files into the project folder, or install them with a package manager and bundle them with a build tool, and load them with relative paths.
- **Requests to web APIs for live data are fine** (weather, news, prices and the like), as an extra on top of a wallpaper that is complete without them:
  - Make the request with `fetch()` from your script after the wallpaper is shown, with a timeout. Never reference web resources in the page itself (`<img src="https://...">`, `<link href="https://...">`): they delay the end of loading, and with it the first property events (section 4).
  - When a request fails or the computer is offline, keep the wallpaper working: show the last known data (kept in `localStorage`) or hide the feature, and try again later.
  - Request rarely: every few minutes at most, with longer waits after errors, and not while the wallpaper is paused.
  - Never put a private API key into the wallpaper: everything in the project folder is published. If an API needs a key, let users enter their own in a text property.
- **Test it offline**: disconnect the network, apply the wallpaper again and check that it looks complete. In the DevTools **Network** tab, no file of the wallpaper itself may come from the web.

### Only valid values in project.json

Every Wallpaper Engine item on the Workshop must have five publishing values: **Type**, **Age Rating**, **Genre**, **Resolution** and **Category**. Publishing an item with invalid values, with more than one value for any of them (such as two genres or two resolutions) or with any of them missing results in a permanent ban of the user's Steam account. Three of them come from `project.json`: the type from the main file (`file`, stored as `type`), the age rating from `contentrating` (with `ratingsex` and `ratingviolence`) and the genre from `tags`. The app adds the resolution and the category itself when it uploads, and it writes `workshopid` and `workshopurl` into `project.json`, which link the project to its Workshop item. An upload made any other way lacks all of this, which is why the user must publish through the app.

The app creates `project.json` when the user imports the wallpaper (section 2). Do not create it yourself: if it does not exist yet, tell the user how to import their folder. When the user asks for "all the files", give them the wallpaper's own files and, for `project.json`, only the entries to add or change, never a complete file.

A web wallpaper's `project.json` has these keys. You may only write the ones marked "you or the user", and only with the values listed:

| Key | Written by | Allowed values |
|---|---|---|
| `type` | the app, from the main file | `"web"`. Never change it. |
| `file` | the app, at import | The main HTML file, relative to the project folder. It must end in `.html`, which makes the wallpaper a web wallpaper. Only change it to follow a rename of that file. |
| `title` | you or the user | The title of the Workshop item, plain text, at most 128 characters. |
| `description` | you or the user | The description of the Workshop item, plain text. The app cuts off anything beyond about 8,000 bytes. |
| `tags` | you or the user | An array with exactly one genre from the list below, such as `[ "Landscape" ]`. Nothing else: any other entry results in a ban (see "Genre" below). |
| `contentrating` | you or the user | `"Everyone"`, `"Questionable"` or `"Mature"`, matching the next two keys. |
| `ratingsex` | you or the user | `"none"`, `"mild"`, `"full"` or `"adult"`. |
| `ratingviolence` | you or the user | `"none"` or `"included"`. |
| `general` | you or the editor | You may edit `properties` and `localization` (section 6). Leave everything else in `general`, such as `supportsaudioprocessing` (section 5.3) and the `schemecolor` entry in `properties`, exactly as the app wrote it. |
| `preview` | the app, when the user creates the preview image while publishing | Never write it. |
| `version` | the app, after every upload | Never write it. It is not a version number for you to raise. |
| `workshopid`, `workshopurl` | the app, after the first upload | Never add, change or remove them, and never copy them from another project. |

Do not add any other key, at any level of the file. If the app has written a key that is not listed here, leave it as it is.

**When to edit `project.json`**: while a project is open in the editor, the editor works on its own copy of `project.json`, read when the project was opened, and writes that copy back whenever it saves: after **File** > **Save**, after any change in **Change Project Settings** or the publishing form, and in some automatic saves. Changes made to the file in the meantime are lost, and the editor does not see them. So ask the user to close the editor (**File** > **Quit**) before you edit `project.json`, and to open the project again afterwards (**File** > **Open Recent**). If the file was already edited while the project was open, ask the user to reopen the project before doing anything else in the editor, and to check that the edit is still in the file. Always keep the JSON valid.

**Genre**: `tags` contains exactly one of these genres, spelled exactly as written here (`Pixel art` with a lowercase `a`, `Sci-Fi` with a capital `F`):

`Abstract`, `Animal`, `Anime`, `Cartoon`, `CGI`, `Cyberpunk`, `Fantasy`, `Game`, `Girls`, `Guys`, `Landscape`, `Medieval`, `Memes`, `MMD`, `Music`, `Nature`, `Pixel art`, `Relaxing`, `Retro`, `Sci-Fi`, `Sports`, `Technology`, `Television`, `Vehicle`, `Unspecified`

Choose the genre that fits the wallpaper best, or `Unspecified` if none does. If the user asks for a genre from the list, use it; if it does not seem to fit, say so and name the one that fits better, and let the user decide. Never put anything else into `tags`: publishing a wallpaper with a second genre, a misspelled genre, a resolution such as `1920 x 1080` or any other tag in it, for example one you have seen on Workshop items, results in a ban of the user's Steam account. Do not depart from the pattern `"tags": [ "Landscape" ]` in any way: one genre from the list, spelled exactly as written, and nothing else. If the user asks for more tags, explain this instead of adding them. The app adds every other tag itself: the type (**Web**), the age rating, the resolution (**Dynamic resolution**), the category (**Wallpaper**), **Audio responsive** when `supportsaudioprocessing` is set (section 5.3) and **Customizable** when `general.properties` holds any property besides `schemecolor`.

**Age rating**: choose it honestly from what the wallpaper shows.

- `ratingviolence`: `"included"` for severe displays of non-real gore or violence, otherwise `"none"`. Characters holding weapons do not count. Real violence is not allowed at all.
- `ratingsex`: `"mild"` for mild partial nudity or mildly sexual themes, `"full"` for nude characters or predominantly sexual themes, `"adult"` for sexual acts or other content for adults only, otherwise `"none"`. Real sexual content is not allowed at all.
- `contentrating`: `"Everyone"` (all ages), `"Questionable"` (parental guidance) or `"Mature"`. With `ratingsex` `"mild"`, it must be `"Questionable"` or `"Mature"`; with `"full"` or `"adult"`, it must be `"Mature"`.
- If the wallpaper shows images, videos or text that you have not seen yourself, such as the user's own artwork, ask the user before you set the rating. Deliberately wrong ratings can get the item removed and the account banned.

Whenever you set the genre or the age rating, tell the user what you chose and why. The app only asks for the age rating when it is missing, so the user should check both in the publishing form before publishing.

### Use only the APIs in this file

Wallpaper Engine provides no JavaScript functions, objects or events for web wallpapers other than the ones in section 5. Do not invent any. If the user needs something this file does not list, tell them that Wallpaper Engine does not provide it.

## 2. Creating, testing and publishing a web wallpaper

1. A web wallpaper starts as a dedicated folder with a main HTML file and everything it needs, and nothing else: the import copies everything in it, and a folder full of unrelated files can freeze the import. The file name must end in `.html` (`.htm` is not recognized).
   - Bundle every file, including frameworks and fonts, instead of loading them from the web at run time: the wallpaper must work offline (section 1).
   - Reference every file with a relative path (`images/background.jpg` or `./images/background.jpg`). The page is opened from a `file:///` URL, so a path that starts with `/`, such as `/assets/index.js`, points to the root of the drive and is blocked.
   - With a build tool such as Vite or webpack, the folder to import is the build output (for example `dist`), never the source folder with `node_modules`. Build tools write paths that start with `/` by default: with Vite, set `base: './'` in its config, and check the built HTML file for `src="/` and `href="/` before importing.
2. The user imports it: **Wallpaper Editor** button in Wallpaper Engine, then drag the HTML file onto **Create Wallpaper** (or click it and select the file), check the **New Web Wallpaper** dialog and click **OK**. Everything at the top level of the folder is copied, except names that start with a dot (such as `.git`), shortcuts and `thumbs.db`. Folders are copied with all their contents, including hidden files and folders inside them.
   - Whenever you tell the user how to import, warn them to put the HTML file into a folder of its own first, together with the files it needs. If the HTML file sits directly on the desktop or in a folder such as Downloads or Documents, Wallpaper Engine imports everything next to it as well, including every folder with all its contents. This can freeze the import, and the copied files become part of the wallpaper, so they would be uploaded when it is published, private files included.
   - Ask the user to check the list of imported files in the **New Web Wallpaper** dialog before clicking **OK**: it should only show the wallpaper's own files.
3. Wallpaper Engine copies the files into a new folder under `wallpaper_engine\projects\myprojects\` and creates `project.json` there, with `file`, `title` (the project name) and `general.properties` containing the `schemecolor` entry; the app adds more keys later. From then on, all work happens in that copy; the original folder is no longer read. The editor's **Edit** > **Open in Explorer** opens the copy. With a build tool, copy each new build into this folder, and never use a build setting that empties the folder first: it would delete `project.json`. Build tools put a hash into file names by default, so each build has new names, and copying it leaves the previous build's files behind, where they are uploaded too. Before copying a new build, delete the old build files (never `project.json` or the preview image), or configure fixed output names.
4. Saving a file in the copy restarts the editor preview. **View** > **Restart Preview** restarts it manually.
5. **File** > **Apply Wallpaper** runs the wallpaper on the desktop. Test there before publishing: the editor preview always receives audio data (section 5.3), the LED plugin only works on the desktop (section 5.6), and the DevTools only connect to the desktop wallpaper. To test user properties, for example to pick a directory, select the wallpaper in the **Installed** tab of Wallpaper Engine and change its properties on the right.
6. To debug, apply the wallpaper, open the Wallpaper Engine settings, **General** tab, **Developers** section, and click **Open Devtools**. The DevTools window closes when the wallpaper is applied again. *No web wallpaper active.* means that no web wallpaper is applied. With web wallpapers on several monitors, the DevTools may connect to another one, so run only this wallpaper while debugging.
7. Before publishing, remove everything that does not belong to the wallpaper: every file in the project folder is uploaded, used or not, including hidden folders such as `.git`. The total must be smaller than 1024 MB.
8. The user publishes in the editor with **Workshop** > **Share Wallpaper on Workshop**. In the publishing form, they:
   - enter the **Title** (required) and the **Description**;
   - choose the **Genre**, and the **Age rating** with its **Change** button (if none is set, the rating dialog opens when they click **Publish**);
   - choose the visibility: **Public**, **Friends only** or **Private**. If **Public** is not offered, their account is restricted;
   - create the preview image with **Capture preview** or **Import file** (required). The preview must be suitable for all ages, even when the wallpaper is rated Mature. **Import file** accepts JPG, PNG and GIF files of at most 1 MB. The app crops JPG and PNG images to a square from their center and scales them down to at most 1024 × 1024 pixels, so a preview image you create should be square, with nothing important near its edges. An animated GIF is used as it is: it must be square, at most 256 × 256 pixels (the app shows 128 × 128) and at most 1 MB, ideally below 500 KB.

   The type, resolution and category are not in the form; the app adds them itself. Publishing does not back up the project, so the user should keep a copy of its folder. Updates can take a while to reach subscribers.

## 3. The runtime environment

The wallpaper runs in a Chromium-based browser (Chromium Embedded Framework) that ships with Wallpaper Engine, on Windows only. Canvas, WebGL and `localStorage` work as usual. Web wallpapers cannot run in Wallpaper Engine for Android, which plays scene and video wallpapers: a wallpaper that should also run on phones has to be built as a scene wallpaper in the Wallpaper Engine editor.

**Files**

- The folder that contains the main HTML file is the project folder. Load project files with relative paths, never with paths that start with `/` (section 2, step 1).
- No other local file can be loaded, except the file selected in a file property and the files in the folder of a directory property, through `file:///` URLs (section 6). Files outside the project folder (`../shared/script.js`, `file:///C:/...`) and symbolic links are blocked without an error message; the request fails in the DevTools **Network** tab. A query string such as `script.js?v=2` changes nothing.
- Requests to web servers work, but only use them for optional live data from web APIs. Every file of the wallpaper itself comes from the project folder, and the wallpaper must work offline (section 1, "Web wallpapers must work offline").

**Video**: use WebM with VP8, VP9 or AV1. Whether an `.mp4` file plays depends on the codec inside it: MP4 with AV1 or VP9 plays, but H.264 and H.265, which most `.mp4` files contain, do not. When converting a video, convert it to WebM. Ogg Theora (`.ogv`) does not play.

**Audio files**: MP3, Ogg (Vorbis or Opus), WebM audio, FLAC and WAV play. AAC (`.m4a`, `.aac`) does not, for the same reason as H.264.

**Input**

- Mouse movement arrives wherever the cursor is, even over other windows. `mouseleave` does not fire when the cursor moves onto a window.
- Left clicks arrive when the user clicks the desktop (an empty spot or an icon), not when they click other windows. A `mouseup` can arrive without a `mousedown`: react to `click` or `mousedown`.
- Every click arrives as a single click: `dblclick` never fires and `event.detail` is always `1`. To react to a double click, compare the times of two `click` events yourself.
- There is no right or middle mouse button, no mouse wheel, no touch and no keyboard input. `shiftKey`, `ctrlKey`, `altKey` and `metaKey` are always `false`, and users cannot type into fields on the page. Offer settings as user properties instead of controls on the page (section 6, "Settings belong in user properties").
- No input arrives while the wallpaper is paused.

**Sound**

- `<audio>`, `<video>` and the Web Audio API work and start without a click, including `autoplay`.
- Wallpaper Engine mutes the whole page in several situations (the user mutes wallpapers, a playback rule, audio output turned off). The page is not told, and `muted` and `volume` do not change.
- Wallpaper Engine has no volume setting for web wallpapers. A wallpaper that plays sound needs a slider property for its volume, ideally with a quiet default. Do not give it the key `volume` (section 6).
- Do not start sound before the first `applyUserProperties` has delivered the volume property. Your startup code runs before it (section 4), so sound started while the page loads plays at the default volume, or with `autoplay` at full volume, until the user's setting arrives. Keep media paused and without `autoplay`, and start playback from `applyUserProperties` once the volume is known.
- `navigator.mediaDevices.getUserMedia()` is always refused. To react to the sound playing on the computer, use the audio listener (section 5.3).

**Timers and AudioContext**: Wallpaper Engine replaces `setTimeout`, `setInterval`, `requestAnimationFrame` and `AudioContext` with its own versions so that it can pause the wallpaper.

- Arguments after the delay are not passed to `setTimeout` and `setInterval` callbacks. Use a closure instead: `setTimeout(function () { show(index); }, 500)`.
- `clearTimeout`, `clearInterval` and `cancelAnimationFrame` work as usual, also for calls that were held back during a pause.
- `new AudioContext()` ignores options such as `sampleRate` and `latencyHint`: read `context.sampleRate` instead of setting it. `instanceof AudioContext` is `false`, so do not detect features with `instanceof AudioContext` or `AudioContext.prototype`.

**Windows, links and the URL**: the wallpaper cannot open windows or leave its page. `window.open()`, links (with or without `target="_blank"`), form submissions and assignments to `location` that lead to another page do nothing. The URL of the page cannot change either: changes to `location.hash`, links to anchors such as `#about` (which therefore do not scroll), `history.pushState()` and `history.replaceState()` are silently ignored. Scroll with `element.scrollIntoView()`, and keep the state of single-page apps in memory, not in the URL (section 4). Do not put links on a wallpaper.

**Frames**: iframes cannot load anything, because Wallpaper Engine blocks every request from them: pages, players and embeds from other sites, such as YouTube videos, stay empty. Play videos with a `<video>` element and a file in the project folder instead.

**Other browser features**: some browser features are turned off because a wallpaper must not interrupt the user or reach into their files, for example `alert()` dialogs, downloads, printing and opening or saving files. Do not implement features like these, and do not try to work around a feature that does not work. Use the in-app alternative instead: `file` and `directory` user properties let users choose images and videos, and the other user properties cover text and settings (section 6). In general, do not build anything that has a better in-app alternative or that could disrupt the ordinary use of the desktop.

**Storage**: `localStorage` keeps its data across restarts. Each monitor, the screensaver and the editor preview have their own storage, so data saved in the editor preview is not there on the desktop. All web wallpapers on the same monitor share one storage. Start every key with a name unique to the wallpaper, and never call `localStorage.clear()`. To reset saved data while testing, remove the wallpaper's keys in the DevTools console with `localStorage.removeItem(...)`; this only affects the monitor that the DevTools are connected to.

**Screen size**: `window.devicePixelRatio` is `1`, one CSS pixel per screen pixel, whatever the Windows display scaling. When the user sets **Texture resolution** to **High Performance**, it is `2` and the page measures half the screen size in CSS pixels. Size canvases from `window.innerWidth` and `window.innerHeight` without multiplying by `devicePixelRatio`, and handle the `resize` event. Mouse coordinates are in CSS pixels in every mode: use them as they are. Support every resolution and aspect ratio, including ultra-wide ones such as 21:9.

**The `<html>` element**: do not set `transform` or `filter` on `document.documentElement.style`. Wallpaper Engine uses them for its own flip and color options and replaces your values. Put such effects on an inner element.

## 4. Script structure

- Wallpaper Engine's functions, and the constants on `window.wallpaperMediaIntegration`, exist from the start, for every script on the page. Create `window.wallpaperPropertyListener` once, at the top level of a script that runs while the page loads, such as an inline `<script>` or a `<script src="...">` at the end of `<body>`. Module scripts (`<script type="module">`, as Vite emits them) load from the project folder like other scripts, and their top level also runs while the page loads. Never create the listener inside an event handler (`window.onload`, `DOMContentLoaded`), a timeout, a promise or after a `fetch`.
- Wallpaper Engine sends the first `applyUserProperties` and `applyGeneralProperties` only once, right after the page has finished loading, and a listener created later misses them. "Finished loading" includes every image, stylesheet and script of the page, so a slow request to a web server delays the first events and the first mouse input. Your own startup code, including `DOMContentLoaded` and `window.onload` handlers, always runs before these events: start with defaults that match the property defaults, and build anything that depends on a setting when the setting arrives, not once at startup.
- Assigning a new object to `window.wallpaperPropertyListener` replaces all of its callbacks. Put every callback into one object, or add callbacks to the existing object: `window.wallpaperPropertyListener = window.wallpaperPropertyListener || {};`.
- Register the audio and media listeners and create `window.wallpaperPluginListener` the same way: once, at the top level of a script that runs while the page loads. Each register function keeps one callback, so calling it again replaces the previous one.
- With a framework such as React or Vue, create the listeners at the top level of the entry script (for example `main.js`), before the app is mounted, not in a component. A component can mount after the first events were sent (for example when it is shown later, or because React runs effects after rendering), or several times, and each run replaces the listener. Keep everything the listeners receive in one shared store outside the components. Merge each `applyUserProperties` call into the store, since later calls contain only the changed properties, and let components read the current values when they mount and subscribe to changes. Only forwarding the events to components is not enough: a component that subscribes late misses the first values. A router must keep the current route in memory, such as Vue Router with `createMemoryHistory()` or React Router with `createMemoryRouter()`: hash and history modes cannot change the URL of a wallpaper (section 3).
- Never reload or navigate the page (`location.reload()`, an assignment to `location`). The reloaded page receives no `applyUserProperties`, `applyGeneralProperties` or `onPluginLoaded`, and Wallpaper Engine's flip and color options are lost until the wallpaper is applied again. To reset the wallpaper, reset your own state in JavaScript.
- Web wallpapers only need to work inside Wallpaper Engine. Call its functions directly, without checking whether they exist.

## 5. JavaScript API

### 5.1 window.wallpaperPropertyListener

```js
window.wallpaperPropertyListener = {
    applyUserProperties: function (properties) {},
    applyGeneralProperties: function (properties) {},
    setPaused: function (isPaused) {},
    userDirectoryFilesAddedOrChanged: function (propertyName, changedFiles) {},
    userDirectoryFilesRemoved: function (propertyName, removedFiles) {}
};
```

Include only the callbacks you need. Wallpaper Engine skips the others.

`window.wallpaperPropertyListener.applyUserProperties(properties)`: called once after the page has loaded, with all user properties, and again whenever the user changes one, with only the changed ones. `properties` maps property keys to objects; read their `.value` (formats in section 6). Always check each key before using it: `if (properties.mykey) { ... }`. Properties that Wallpaper Engine adds itself, such as `schemecolor` and the ones for its flip, color and audio recording options, can appear too: react only to your own keys.

`window.wallpaperPropertyListener.applyGeneralProperties(properties)`: called once after the page has loaded and again when the user changes Wallpaper Engine's settings. `properties.fps` is the user's FPS limit as a whole number, usually between 10 and the refresh rate of their fastest monitor (section 5.7). `properties.language` is the language selected in Wallpaper Engine, or the language of Steam if the user has not picked one, such as `en-us`, `de-de` or `zh-chs`. Use it to translate the wallpaper's own text, fall back to English for codes you do not support, and update the text whenever it changes. Check each key as above.

`window.wallpaperPropertyListener.setPaused(isPaused)`: called with `true` just before Wallpaper Engine pauses the wallpaper, for example because of the user's playback settings, and with `false` right after it resumes. If the wallpaper starts while it should be paused, for example while a fullscreen game is running, `setPaused(true)` is called right after the page has finished loading.

- While paused, Wallpaper Engine pauses CSS animations, the `<video>` and `<audio>` elements in the document and `AudioContext` objects created with `new AudioContext()`, and resumes the ones it paused when the pause ends. Media that is not in the document, such as a `new Audio()` object, keeps playing: pause and resume it yourself in `setPaused`.
- Calls to `requestAnimationFrame`, `setTimeout` and `setInterval` made during the pause are held back until it resumes (`cancelAnimationFrame`, `clearTimeout` and `clearInterval` still cancel them), and intervals created before the pause skip their callbacks. Calls made inside `setPaused(true)` itself are not held back: Wallpaper Engine pauses the page right after the callback returns.
- Everything else keeps running: Web Workers, WebSockets, network callbacks, image and media `load` events, CSS transitions, animations started with `element.animate()`, timeouts scheduled before the pause, the one frame already requested with `requestAnimationFrame` when the pause begins, and Wallpaper Engine's own callbacks, such as the media listeners and answers to `window.wallpaperRequestRandomFileForProperty`. Stop such work in `setPaused`, or start it from your `requestAnimationFrame` loop, which stops after that frame.
- After resuming, `performance.now()` has moved on by the length of the pause.
- With the **Stop (free memory)** playback setting, Wallpaper Engine unloads the wallpaper and later loads it again from the start, without calling `setPaused`.

`window.wallpaperPropertyListener.userDirectoryFilesAddedOrChanged(propertyName, changedFiles)` and `window.wallpaperPropertyListener.userDirectoryFilesRemoved(propertyName, removedFiles)`: only for directory properties in `fetchall` mode (section 6).

- `propertyName` is the key of the directory property. The arrays hold absolute paths with forward slashes, already URL-encoded down to the colon after the drive letter, such as `C%3A/Users/Ana/My%20Pictures/sun.jpg`: load a file with `'file:///' + path`, and decode a path with `decodeURIComponent` before you show it to users.
- When the page loads and when the user selects a directory, every file arrives, including files in subfolders, before `applyUserProperties` reports the directory property itself. Only files with an extension of the property's file type are included.
- Paths arrive in batches of about 200, so a callback can run several times in a row: add paths to your list instead of replacing it. A changed file is reported again, so skip paths already in your list.
- The directory is watched: the callbacks run again when files are added, changed or deleted. When the user selects a different directory or clears the property, every previous path arrives in `userDirectoryFilesRemoved`.
- A user can select a directory with thousands of files. Keep all paths in your list, but only load the few files you are about to show, and release the others.

### 5.2 window.wallpaperRequestRandomFileForProperty

`window.wallpaperRequestRandomFileForProperty(propertyKey, callback)`: for directory properties in `ondemand` mode (section 6). Wallpaper Engine calls `callback(propertyName, filePath)` asynchronously with the absolute path of one file from the directory.

- `filePath` is not URL-encoded, unlike all other paths: replace `%` with `%25` and `#` with `%23` before you load `'file:///' + filePath`.
- `filePath` is an empty string when no directory is selected, the directory no longer exists or it has no supported files. It is also empty before `applyUserProperties` has reported the directory property, and for a key that is not a directory property. Show a fallback: an image that ships with the wallpaper, or something your code draws.
- Files come in a shuffled order. As long as the directory does not change, every file is returned once before the order is shuffled again, and the same file is not returned twice in a row unless the directory holds only one file, which then comes back every time. Files added later are picked up.
- To cycle through files, call it on a timer. Also call it from `applyUserProperties` when that reports the directory property, since the user selected, changed or removed the directory; such a call already returns a file from the new directory. Call it several times to get several files.

### 5.3 window.wallpaperRegisterAudioListener

`window.wallpaperRegisterAudioListener(callback)`: Wallpaper Engine calls `callback(audioArray)` about 30 times per second with the volume levels of the audio playing on the computer.

- `audioArray` has 128 numbers: indices 0 to 63 are the left channel, 64 to 127 the right channel, each from bass (low indices) to treble (high indices).
- The values are linear volume levels, not decibels: most sounds give small values, and only loud peaks give large ones. How high they go depends on the music, the volume it is played at and the user's **Recording volume** setting, which scales all values: even loud music can stay far below 1 on one computer and exceed 1 on another. Never assume a fixed range, and clamp the values, for example with `Math.min(value, 1)`. Drawn as they are, bars often barely move.
- Two techniques make an audio visualization look good on every computer. The template in section 7 uses both, as does the audio visualization example in the docs (section 10): keep them when you adapt the template, and suggest them for visualizations that draw the raw values (section 9). `elapsed` is the time in seconds since the last frame you drew, not the template's `dt` (section 5.7).
  - **Automatic gain**: scale the values to the loudest recent value, so the visualization uses its full height whatever the volume settings. Keep a `peak` that takes the largest value of the latest array and otherwise fades slowly, such as `peak = Math.max(Math.max.apply(null, audioArray), peak * Math.exp(-0.5 * elapsed), 0.001)`, divide each value by it, and take `Math.sqrt` of the result to lift low values.
  - **Smoothing**: audio data arrives only about 30 times per second, so bars that jump to each new value look erratic. In every frame you draw, move each bar part of the way towards its latest value, `level += (target - level) * (1 - Math.exp(-speed * elapsed))`, with a higher `speed` for rising (about 30) than for falling (about 8). Keep drawing while the bars still move, and stop once they have settled.
- There is one audio listener per page; registering again replaces it.
- The callback is not called while the wallpaper is paused, or while the user has turned off the wallpaper's **Audio recording** property. Store the latest array in the callback and draw from a `requestAnimationFrame` loop (section 7), so the wallpaper keeps animating without audio.

On the desktop, Wallpaper Engine only sends audio data to wallpapers whose `project.json` contains `"supportsaudioprocessing": true` in its `general` object. The editor manages this flag: whenever it saves the project, it sets the flag if the preview has registered an audio listener and removes it if not. Since the editor preview always receives audio, a visualizer that works in the preview but not on the desktop usually lacks the flag: ask the user to save the project with **File** > **Save** in the editor while the preview runs, then apply the wallpaper again. That save writes the editor's copy of `project.json`, so it must not happen while hand edits to the file are pending (section 1, "When to edit `project.json`").

Do not add the flag yourself, even though the visualizer guide mentions adding it by hand as a last resort for users: the editor removes it again on its next save unless the preview has registered an audio listener, so a hand-added flag only hides the real problem. If the flag is still missing after saving, the registration is the problem. Make sure `window.wallpaperRegisterAudioListener` runs while the page loads, at the top level, and not inside `window.onload`, a timeout, a promise or a check that fails in the preview. With the flag, Wallpaper Engine adds the **Audio recording** property, and the published item is tagged **Audio responsive**.

### 5.4 Media integration

Information about the media playing in other applications, such as Spotify: any player that supports the Windows media overlay. Sound that the wallpaper plays itself is not reported. Some players need an option of their own turned on first. The events do not say which player the information comes from, so a wallpaper cannot limit itself to one player. Media integration needs Windows 10 version 1809 or newer and **Media integration support** turned on in the **General** tab of the Wallpaper Engine settings (it is on by default); users can exclude players with **Media blocklist** in the same tab.

Register each listener once, at the top level, as described in section 4. Shortly after registration, Wallpaper Engine sends the current state: the media status (`event.enabled`), the track if it has a title, the cover if there is one, the playback state unless playback is stopped, and the timeline if the player provides it. After that, each listener is only called when its part changes. Start with an empty track, no cover and the state `PLAYBACK_STOPPED`. When playback stops, the playback listener receives `PLAYBACK_STOPPED`. When the player closes and no other player is left, the properties listener receives empty strings, the thumbnail has no cover and the playback state becomes `PLAYBACK_STOPPED`.

- `window.wallpaperRegisterMediaStatusListener(callback)`: `event.enabled` is a boolean, `false` when media integration is turned off or unavailable.
- `window.wallpaperRegisterMediaPropertiesListener(callback)`: `event.title`, `event.artist`, `event.subTitle`, `event.albumTitle`, `event.albumArtist`, `event.genres` (comma-separated) and `event.contentType` (`'music'`, `'video'`, `'image'` or `''`). Fields that the player does not provide are empty strings, never `undefined` or `null`.
- `window.wallpaperRegisterMediaThumbnailListener(callback)`: `event.thumbnail` is a `data:image/png;base64,...` URL of the cover, usable as an image `src` or in CSS `url()`. The cover has a low resolution: show it small, or blurred as a background. Without a cover, the part after the comma is empty (`event.thumbnail.endsWith(',')`) and all colors are `#000000`. Colors are `#RRGGBB` strings: `event.primaryColor`, `event.secondaryColor`, `event.tertiaryColor`, `event.textColor` (readable on the primary color) and `event.highContrastColor` (black or white).
- `window.wallpaperRegisterMediaPlaybackListener(callback)`: compare `event.state` with the constants on `window.wallpaperMediaIntegration`: `window.wallpaperMediaIntegration.PLAYBACK_PLAYING` (1), `window.wallpaperMediaIntegration.PLAYBACK_PAUSED` (2) and `window.wallpaperMediaIntegration.PLAYBACK_STOPPED` (0).
- `window.wallpaperRegisterMediaTimelineListener(callback)`: `event.position` and `event.duration` in whole seconds; `duration` is 0 when the player does not provide it. Many players report the timeline rarely or never, and the wallpaper must work without it. For a progress bar, store `position` with `performance.now()` and advance it yourself while the state is `PLAYBACK_PLAYING`.

### 5.5 window.wallpaperGetUtilities

`window.wallpaperGetUtilities()` returns an object with two functions that return their result directly. It can be called at any time, including at the top level while the page loads.

- `window.wallpaperGetUtilities().isScreensaver()`: `true` when the wallpaper runs as the Wallpaper Engine screensaver.
- `window.wallpaperGetUtilities().isWallpaper()`: `true` when it runs as a desktop wallpaper; always the opposite of `isScreensaver()`.

The screensaver loads its own copy of the page, so the values never change while a page runs: check them once, for example to hide interactive elements in the screensaver.

### 5.6 RGB hardware (LED plugin)

Wallpaper Engine's LED plugin lets a wallpaper control the lighting of Corsair (iCUE) and Razer (Chroma) devices. When the plugin loads, Wallpaper Engine creates `window.wpPlugins.led` (and `window.cue` for Corsair) and then calls `onPluginLoaded` on `window.wallpaperPluginListener`. Neither object exists while the page loads.

```js
let ledPluginLoaded = false;
let cueDeviceCount = 0;

window.wallpaperPluginListener = {
    onPluginLoaded: function (name, version) {
        if (name === 'led') {
            ledPluginLoaded = true;
        }
        if (name === 'cue' && window.cue) {
            window.cue.getDeviceCount(function (count) {
                cueDeviceCount = count;
            });
        }
    }
};
```

- Create `window.wallpaperPluginListener` once, at the top level, while the page loads (section 4). `onPluginLoaded` is called once per plugin after the page has loaded, possibly much later because of the user's plugin load delay, or never if the plugin is disabled or failed to load. A listener created later misses the call. Check `ledPluginLoaded` every time before sending colors.
- Every time `led` loads, it is also reported as `cue`, for older wallpapers; `cue` does not mean that iCUE is running or that Corsair devices are connected.
- The plugin only loads for applied wallpapers: in the editor preview, `onPluginLoaded` is never called. Test LED code with **File** > **Apply Wallpaper**. In the **Plugins** tab of the Wallpaper Engine settings, the LED plugin must be ticked and show **Loaded**, and in its options (gear icon), **Enable Web effects** and **Enable Chroma SDK integration** (Razer) or **Enable iCUE integration** (Corsair) must be on. Without RGB hardware, the Razer Chroma Emulator shows virtual Razer devices.

`window.wpPlugins.led.setAllDevicesByImageData(encodedImageData, width, height)` sends an image to all devices, which map it to their LEDs:

- `encodedImageData` is a string with one character per color channel: red, green and blue of each pixel, row by row from the top left, so its length is `width * height * 3`. It must be a string built as shown below: an `ImageData` object or a typed array is sent as empty data.
- Draw into a small hidden canvas of about 100 × 20 pixels (scale larger content down with `drawImage`), then convert and send it right after each draw. A full-size canvas makes `String.fromCharCode.apply` throw a `RangeError`.
- The alpha channel is dropped: transparent pixels are sent as black, which turns LEDs off. Fill the canvas background first.
- If the LED colors follow the audio, add an idle animation or a base color, so the devices do not go dark while nothing is playing.
- Users can boost LED colors or reduce the LED update rate in the plugin options.

```js
function getEncodedCanvasImageData(canvas) {
    const imageData = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height);
    const colorArray = [];
    for (let d = 0; d < imageData.data.length; d += 4) {
        const write = d / 4 * 3;
        colorArray[write] = imageData.data[d];
        colorArray[write + 1] = imageData.data[d + 1];
        colorArray[write + 2] = imageData.data[d + 2];
    }
    return String.fromCharCode.apply(null, colorArray);
}

function updateLeds(ledCanvas) {
    if (!ledPluginLoaded) {
        return;
    }
    window.wpPlugins.led.setAllDevicesByImageData(getEncodedCanvasImageData(ledCanvas), ledCanvas.width, ledCanvas.height);
}
```

Corsair devices also offer functions of version 3 of the iCUE SDK on `window.cue`. Version 4 of the SDK renamed or removed most of them, so use only the names below. Use them only after `onPluginLoaded` has reported `cue`, and only if `window.cue.getDeviceCount` reported at least one device. Device indices run from 0 to the device count minus 1. Results arrive through callbacks:

- `window.cue.getProtocolDetails(callback)`: `{ sdkVersion, serverVersion, sdkProtocolVersion, serverProtocolVersion, breakingChanges }`.
- `window.cue.getDeviceCount(callback)`: the number of devices.
- `window.cue.getDeviceInfo(deviceIndex, callback)`: `{ type, model, physicalLayout, logicalLayout, ledCount, capsMask }`, where `type` is a name such as `'CDT_Keyboard'`.
- `window.cue.getLedPositionsByDeviceIndex(deviceIndex, callback)`: an array of `{ ledId, ledIdName, top, left, width, height }`, sizes in millimeters.
- `window.cue.setLedsColorsAsync(arrayOfLEDColors)`: sets LEDs from an array of `{ ledId, r, g, b }`, values 0 to 255.
- `window.cue.setAllLedsColorsAsync(deviceIndexOrArray, { r, g, b })`: one color for all LEDs of a device or an array of devices.
- `window.cue.setLedColorsByImageData(deviceIndexOrArray, encodedImageData, width, height)`: like `setAllDevicesByImageData`, for specific devices.

Pass exactly the arguments shown, with the callback last, to these functions and to `setAllDevicesByImageData`. A call with a missing or extra argument does nothing and throws no error, for example `getDeviceCount()` without a callback, a completion callback added to `setLedsColorsAsync`, or `setAllDevicesByImageData` without width and height. None of these functions returns a value.

### 5.7 FPS limit

Wallpaper Engine does not limit the frame rate of web wallpapers. It only passes the user's **FPS** setting through `applyGeneralProperties`, and the wallpaper has to apply it, as the template in section 7 does. Without that, `requestAnimationFrame` runs at the display's refresh rate. The limit only throttles your own drawing code: CSS animations, CSS transitions and videos are not affected.

- Apply the user's **FPS** setting. Do not add an FPS property of your own instead.
- Until `applyGeneralProperties` reports the setting, limit to 30 FPS, as the template does. Never start without a limit: if the setting does not arrive, for example because another script replaced the listener, the wallpaper would run at the refresh rate all day.
- Within the limit, still draw only when something has changed (section 1, "Performance comes first").
- Use `requestAnimationFrame`, not `setInterval`, for drawing.
- Calculate positions from the current time (`now` in the template), not from the number of frames drawn, so speed is the same at any FPS limit. Do not move things by adding up the template's `dt`: on a frame you draw, it is the time since the browser's last frame, not since the last frame you drew, so movement based on it slows down under an FPS limit. To ease a value towards a target, such as bars that follow the audio, scale each step by the time since the last frame you drew, measured yourself, not by `dt`.
- `dt` is clamped to one second, since the clock jumps after a pause.

## 6. User properties

User properties let users configure the wallpaper in the **Installed** tab of Wallpaper Engine.

**Settings belong in user properties.** Make everything that users can configure a user property, not a control on the wallpaper itself such as buttons, sliders, a gear icon or a settings panel. This is not a hard rule, but a strong recommendation:

- Users expect to configure wallpapers in the **Installed** tab, where every wallpaper offers its settings the same way.
- Property values are saved with the user's settings and presets. Settings that the page stores itself in `localStorage` are separate for each monitor and for the screensaver, and are not part of presets.
- Properties can be translated, grouped and hidden with display conditions.
- Controls on the wallpaper clutter the desktop, sit under desktop icons and behind windows, get clicked by accident, and are hard to use with the little input a wallpaper receives: no keyboard, no right mouse button, no mouse wheel (section 3).

Interaction that is part of the wallpaper itself is fine, such as clicking to spawn particles or a small game. If the user asks for on-screen settings, recommend user properties and explain why. If they still want on-screen settings, keep them small and out of the way.

The preferred way to create user properties is the editor: **Edit** > **Change Project Settings** > **Add Property**. Give the user the title, type, key and default values to enter. You can also write them into `general.properties` in `project.json`, following the rules in section 1, including "When to edit `project.json`".

**Keys**: lowercase letters, digits and underscores. The editor generates a key from the title: lowercase, other characters removed, an underscore in front of a leading digit, `newproperty` if nothing is left, and a number added to keys already in use. The key can be changed while the property is created. Once a wallpaper is published, never rename or remove a key: users' settings and presets are stored by key. Add new properties instead.

Never use a key that Wallpaper Engine uses for its own options. Properties with the keys `volume`, `rate`, `alignment`, `alignmentposition`, `alignmentx`, `alignmenty`, `alignmentz` or `cameraparallax` are removed before the wallpaper loads, so they never appear in the **Installed** tab or in `applyUserProperties`. `schemecolor`, `audioprocessing`, `alignmentfliph` and keys that start with `wec_` or `wcc_` also belong to Wallpaper Engine. For a volume slider, use a key such as `musicvolume`. The editor generates `volume` from the title *Volume*, so tell the user to change the key while creating the property.

**Value formats** (`properties.<key>.value` in `applyUserProperties`):

| `type` | Editor name | `.value` |
|---|---|---|
| `color` | Color | A string of three numbers from 0 to 1, separated by spaces, such as `"1 0.5 0"`. Convert it for CSS: `'rgb(' + value.split(' ').map(function (c) { return Math.ceil(c * 255); }) + ')'`. |
| `slider` | Slider | A number between the property's `min` and `max`. Users can also type a value next to the slider, which is not rounded to the slider's steps: round it yourself where you need whole numbers. |
| `bool` | Checkbox | `true` or `false`. |
| `combo` | Combo | The `value` of the selected option, a string: compare with `'2'`, not `2`. `.text` is the property title, not the option label. To get the selected option's label, find the entry with the same `value` in `.options`; labels can be `user_` translation tokens rather than display text. |
| `textinput` | Text | A string. |
| `file` | File | The absolute path of the selected file, already URL-encoded down to the colon after the drive letter (`C%3A/Users/Ana/My%20Pictures/sun.jpg`), or `''` when none is selected. Load it with `'file:///' + value`; in CSS use `'url("file:///' + value + '")'` with the double quotes. To show the file name to users, decode it with `decodeURIComponent`. Always provide a fallback. |
| `directory` | Directory | The path of the selected directory, or `''` when none is selected. Its files arrive through section 5.1 (`fetchall`) or 5.2 (`ondemand`). |

File properties accept images (.jpg, .jpeg, .jfif, .png, .bmp, .gif, .svg, .webp) or videos (.webm, .ogg, .ogv). Directory properties accept images (.png, .apng, .jpg, .jpeg, .bmp, .gif, .svg, .webp) or videos (.webm, .ogv), including subfolders. Of these, only WebM videos play reliably (section 3). The files users pick stay on their own computer: never put test images or videos for these properties into the project folder, since everything in it is uploaded.

**Layout elements** hold no setting and never reach `applyUserProperties` with a meaningful value; they only structure the list. In the editor, they are in the **Layout** group of the **Type** dropdown:

| `type` | Editor name | What it shows, and its keys besides `type` and `order` |
|---|---|---|
| `group` | Group | The start of a section that users can collapse, with `text` as its heading. The section runs until the next `groupend` or the next `group`. Groups start collapsed in the **Installed** tab, so keep the options that most users change outside of groups. |
| `groupend` | Group end | The end of the current group. It has no other keys, not even `condition`. |
| `title` | Title | A heading: `text`. |
| `text` | Description | A block of text: `text`, and `alerttype`, which is `"none"` for plain text or `"success"`, `"info"`, `"warning"` or `"danger"` for a colored box. This is not an input field: the editor's **Text** type is `textinput`. |
| `image` | Image | An image: `image` is its path in the project folder, which must be in the `assets` folder (`"assets/logo.png"`). `alignment` is `"center"` or `"fit"` (fitted to the width of the list), and the optional `url` opens when users click the image. PNG, APNG, JPEG, GIF, WebP or AVIF, at most 1000 x 1000 pixels and 1 MB. No `text`. |
| `divider` | Divider | A separator: `style` and, for some styles, `color` or `hue` (below). No `text`. |

Create images in the editor: it checks the limits and copies the file into the `assets` folder. Never add a larger image to `project.json` yourself, and never tell the user to replace the file in the `assets` folder afterwards: the editor refuses larger images, so publishing one is treated as tampering and results in a ban of the user's Steam account. If the user's image is too large, have them scale it down before they import it. The editor also writes an empty `value` for layout elements other than `groupend`; it has no meaning.

**Divider styles**: `style` is one of these values, listed with its name in the editor's **Style** dropdown. An unknown style shows as `fade`.

- Without further keys: `fade` (**Fade rule**), `groove` (**Engraved groove**), `notch` (**Notched diamond**), `dots` (**Dotted trail**), `hatch` (**Hatch band**), `flow` (**Scrolling spectrum**), `ants` (**Marching ants**), `sonar` (**Sonar pulse**), `stream` (**Ticker stream**), `longhue` (**Longer hue**).
- With `color`, three numbers from 0 to 1 like a color property; the editor starts with `"0.933333 0.933333 0.933333"`: `shimmer` (**Shimmer sweep**, field **Sweep color**), `pulse` (**Breathing glow**, field **Glow color**), `phase` (**Phase**), `harmonicdrift` (**Harmonic drift**) and `counter` (**Counter**), whose field is **Color**.
- With `hue`, a number from 0 to 1 around the color wheel (field **Hue shift**): `wave` (**Sine wave**), `warp` (**Hyperspace streaks**), `blendshift` (**Blend shift**), `multiply` (**Band multiply**), `clusterslide` (**Cluster slide**), `ripple` (**Caustic ripple**), `spread` (**Lichen spread**). The editor starts each of them with the style's own hue, which shows its colors unchanged.
- The other styles take neither `color` nor `hue`, and no style takes both.

**Formatting**: the `text` of properties and layout elements, and its translations, support a small set of Markdown: `**bold**`, `*italic*`, `~~strikethrough~~`, links written as `[label](https://example.com)`, and line breaks (a new line in the text, written as `\n` inside a JSON string; in the editor, only the Description field takes several lines). A backslash in front of `*`, `~`, `[`, `]`, `(`, `)` or `\` shows the character itself. HTML is not supported: it can still render in the creator's own local copy, but subscribers of the Workshop item see the tags as plain text, so never use it. The labels of combo options are plain text. Links can point to web addresses (`https://`, `http://` or starting with `www.`), to an e-mail address (`mailto:` with a single recipient) or to a Workshop item (`steam://url/CommunityFilePage/` followed by its ID), with at most 2000 characters; other links are shown as plain text, and users confirm each link before it opens.

**Display conditions** hide a property in the interface depending on others: `"condition": "showclock.value == true"`. Conditions are expressions that refer to other properties by key followed by `.value`, with `==`, `!=`, `===`, `!==`, `<`, `>`, `<=`, `>=`, `&&`, `||`, `!`, parentheses, the conditional operator (`condition ? a : b`), and string or number literals; compare combo values with quoted strings. Texts also offer `length` and the functions `includes`, `startsWith`, `endsWith`, `indexOf` and `split`. Other functions, browser globals and the `$` character are not available. The editor warns about a condition it cannot evaluate, and Wallpaper Engine ignores such a condition, so the property is always visible. A misspelled key is not reported: it counts as having no value. Display conditions work on all properties and layout elements except `groupend`, and a condition on a group hides the whole group. A condition only hides the property: the wallpaper still receives its value, so check the dependency in your code as well.

**Properties added by Wallpaper Engine**: `schemecolor` (**Scheme color**, set in **Change Project Settings**, readable like a color property) lives in `general.properties`; leave its entry as it is. The flip, color and **Audio recording** options are added by Wallpaper Engine itself.

**The JSON of a property**, inside `general.properties` (the rest of `project.json` is described in section 1):

```json
{
    "general": {
        "properties": {
            "showclock": {
                "order": 100,
                "text": "Show clock",
                "type": "bool",
                "value": true
            },
            "clockstyle": {
                "condition": "showclock.value == true",
                "options": [
                    { "label": "Digital", "value": "digital" },
                    { "label": "Analog", "value": "analog" }
                ],
                "order": 101,
                "text": "Clock style",
                "type": "combo",
                "value": "digital"
            },
            "photos": {
                "fileType": "image",
                "mode": "ondemand",
                "order": 102,
                "text": "Photos",
                "type": "directory",
                "value": ""
            }
        }
    }
}
```

- Every property: `type`, `text` (the title, with the Markdown above, or a translation token), `value` (the default), `order` (the position; the editor numbers properties from 100) and optionally `condition`. Layout elements have the keys in the table above.
- `slider`: `min`, `max` and `fraction`. For whole numbers, write `"fraction": false` without `precision` and `step`: the slider then moves in steps of 1. For decimals, write `"fraction": true` with `precision`, the number of decimal places plus one (1 to 4), and the matching `step`: `1`, `0.1`, `0.01` or `0.001`. For one decimal place: `"fraction": true, "precision": 2, "step": 0.1`. In the editor, **Fraction** is on for new sliders, and **Decimal Places** is the number of decimals.
- `combo`: `options`, an array of `{ "label": "...", "value": "..." }`. Write every option `value` and the default `value` as strings, in quotes (`"value": "2"`), as the editor does; a number in the JSON reaches your code as a number. The default `value` must equal the `value` of one option. In the editor, each option is a row with a **Label** and a **Value**; if no default is picked, the first option becomes the default.
- `file`: `fileType`, `"image"` or `"video"`. Any other value, or no `fileType`, counts as `"image"`. The default `value` is `""`: users pick the file in the **Installed** tab.
- `directory`: `fileType` as for `file`, `"value": ""`, and `mode`, which is required: `"ondemand"` (what the editor selects for new directory properties) or `"fetchall"`. Without `mode`, or with any other value, Wallpaper Engine shows a *Web Wallpaper Error* message ("Web wallpaper property not configured correctly") and loads no files for that property. In the editor, these are **File type** (**Image** or **Video**) and **Fetch mode** (**On demand** for `ondemand`, **All** for `fetchall`).

Layout elements in `general.properties`, continuing the example above:

```json
"clocksection": { "order": 103, "text": "Clock", "type": "group", "value": "" },
"clocknote": { "alerttype": "info", "order": 104, "text": "The clock follows the **Windows** time format.", "type": "text", "value": "" },
"clockdivider": { "color": "0.933333 0.933333 0.933333", "order": 105, "style": "shimmer", "type": "divider", "value": "" },
"logo": { "alignment": "center", "image": "assets/logo.png", "order": 106, "type": "image", "url": "https://example.com", "value": "" },
"clocksectionend": { "order": 107, "type": "groupend" }
```

**Translations** live in `general.localization`, next to `properties`: an object with one member per language code (`en-us`, `de-de`, `zh-chs`, ...), each mapping tokens to texts. Use tokens that start with `user_` in `text` and in option `label`s, and always include `en-us`, the fallback for languages you did not translate. Never use `ui_` for your own tokens and never guess `ui_` token names: they are Wallpaper Engine's own texts. To use them for common words such as Color, Speed or Opacity, the user picks **Built-in translation** in **Change Project Settings** > **Edit Translations**, where the editor also offers everything else described here. To translate text that the wallpaper shows itself, use `properties.language` from `applyGeneralProperties` and fall back to English for codes you do not support.

**Language codes**: these are all languages of Wallpaper Engine. The same codes are used in `general.localization` and in `properties.language`: `ar-sa` Arabic, `be-by` Belarusian, `bg-bg` Bulgarian, `cs-cz` Czech, `da-dk` Danish, `de-de` German, `el-gr` Greek, `en-us` English, `es-419` Spanish (Latin America), `es-es` Spanish (Spain), `fa-ir` Persian, `fi-fi` Finnish, `fil-ph` Filipino, `fr-fr` French, `he-il` Hebrew, `hu-hu` Hungarian, `id-id` Indonesian, `it-it` Italian, `ja-jp` Japanese, `ko-kr` Korean, `lt-lt` Lithuanian, `ms-my` Malay, `nb-no` Norwegian, `nl-nl` Dutch, `pl-pl` Polish, `pt-br` Portuguese (Brazil), `pt-pt` Portuguese (Portugal), `ro-ro` Romanian, `ru-ru` Russian, `sk-sk` Slovak, `sl-si` Slovenian, `sv-se` Swedish, `th-th` Thai, `tr-tr` Turkish, `uk-ua` Ukrainian, `vi-vn` Vietnamese, `zh-chs` Chinese (Simplified), `zh-cht` Chinese (Traditional). Use these exact codes; similar ones such as `en`, `de` or `zh-cn` do not exist.

**Most used languages**: ranked by how many Steam users use them, the twelve most used languages are English (`en-us`), Simplified Chinese (`zh-chs`), Russian (`ru-ru`), Spanish (Spain) (`es-es`), Portuguese (Brazil) (`pt-br`), German (`de-de`), Japanese (`ja-jp`), French (`fr-fr`), Polish (`pl-pl`), Korean (`ko-kr`), Turkish (`tr-tr`) and Traditional Chinese (`zh-cht`). Together, these twelve cover more than 90% of Steam users, and English, Simplified Chinese and Russian alone about 70%. When the user does not want to translate into every language, suggest these first. A Spanish or Portuguese translation can serve both variants: put it under both `es-es` and `es-419`, or both `pt-br` and `pt-pt`.

```json
"localization": {
    "en-us": { "user_clockstyle": "Clock style" },
    "de-de": { "user_clockstyle": "Uhrstil" }
}
```

## 7. Template

A complete wallpaper that follows the rules above: one property listener, the user's FPS limit, audio bars with automatic gain and smoothing (section 5.3), drawn from a `requestAnimationFrame` loop that draws only while something changes, and a canvas that follows the window size. It expects two user properties, created in the editor or in `general.properties`; `sensitivity` scales the bars after the automatic gain:

```json
"barcolor": { "order": 100, "text": "Bar color", "type": "color", "value": "1 1 1" },
"sensitivity": { "fraction": true, "max": 3, "min": 0, "order": 101, "precision": 2, "step": 0.1, "text": "Sensitivity", "type": "slider", "value": 1 }
```

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <style>
        html, body { margin: 0; width: 100%; height: 100%; overflow: hidden; background: #000; }
        canvas { display: block; width: 100vw; height: 100vh; }
    </style>
</head>
<body>
    <canvas id="canvas"></canvas>
    <script>
    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');

    const settings = {
        fps: 30, // a safe limit until Wallpaper Engine reports the user's setting
        barColor: 'rgb(255,255,255)',
        sensitivity: 1
    };
    let audio = new Array(128).fill(0);  // the latest audio data
    const levels = new Array(128).fill(0); // the bar heights that are drawn, from 0 to 1
    let peak = 0.001;                    // automatic gain: the loudest recent audio value
    let audioAge = 0;                    // seconds since the latest audio data arrived
    let changed = true; // draw only when something has changed since the last drawing

    // Created once, at the top level, so it receives the first events after loading
    window.wallpaperPropertyListener = {
        applyUserProperties: function (properties) {
            // Only changed properties are included: check every key
            if (properties.barcolor) {
                const rgb = properties.barcolor.value.split(' ').map(function (c) {
                    return Math.ceil(c * 255);
                });
                settings.barColor = 'rgb(' + rgb + ')';
            }
            if (properties.sensitivity) {
                settings.sensitivity = properties.sensitivity.value;
            }
            changed = true;
        },
        applyGeneralProperties: function (properties) {
            if (properties.fps) {
                settings.fps = properties.fps;
            }
        }
    };

    // Only store the latest audio data here; the animation loop draws it,
    // within the user's FPS limit
    window.wallpaperRegisterAudioListener(function (audioArray) {
        audio = audioArray;
        audioAge = 0;
    });

    function resize() {
        // CSS pixels, without devicePixelRatio
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
        changed = true;
    }
    window.addEventListener('resize', resize);
    resize();

    let last = performance.now() / 1000;
    let lastDraw = last;
    let fpsThreshold = 0;

    function run() {
        window.requestAnimationFrame(run);

        const now = performance.now() / 1000;
        // Time since the browser's last frame, for the FPS check only;
        // clamped because the clock jumps after a pause
        const dt = Math.min(now - last, 1);
        last = now;
        const interval = 1 / settings.fps;
        fpsThreshold += dt;
        if (fpsThreshold < interval) {
            return;
        }
        fpsThreshold %= interval;

        // Time since the last frame drawn, for easing; limited because the clock jumps after a pause
        const elapsed = Math.min(now - lastDraw, 0.25);
        lastDraw = now;

        // Without audio data for half a second (paused, Audio recording off), let the bars fall back
        audioAge += elapsed;
        const receiving = audioAge < 0.5;

        // Automatic gain: scale to the loudest recent value, which fades slowly
        peak = Math.max(Math.max.apply(null, audio), peak * Math.exp(-0.5 * elapsed), 0.001);

        // Smoothing: each bar moves part of the way to its target, faster up than down
        const rise = 1 - Math.exp(-30 * elapsed);
        const fall = 1 - Math.exp(-8 * elapsed);
        for (let i = 0; i < 128; i++) {
            // Math.sqrt lifts quiet values; Math.min keeps the bars inside the canvas
            const target = receiving ? Math.min(Math.sqrt(audio[i] / peak) * settings.sensitivity, 1) : 0;
            const diff = target - levels[i];
            if (Math.abs(diff) * canvas.height < 0.5) {
                levels[i] = target; // less than half a pixel away: settle
            } else {
                levels[i] += diff * (diff > 0 ? rise : fall);
                changed = true;
            }
        }

        // Nothing new to show, for example during silence: skip the drawing, which is the expensive part
        if (!changed) {
            return;
        }
        changed = false;

        // Draw here. Position anything that moves from `now`, not by adding up `dt`
        ctx.fillStyle = '#000';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = settings.barColor;
        const barWidth = canvas.width / 64;
        for (let i = 0; i < 64; i++) {
            // Average the left (0-63) and right (64-127) channel
            const height = Math.round((levels[i] + levels[i + 64]) / 2 * canvas.height);
            ctx.fillRect(Math.floor(i * barWidth), canvas.height - height, Math.ceil(barWidth) - 1, height);
        }
    }
    window.requestAnimationFrame(run);
    </script>
</body>
</html>
```

### Full-screen shader

For an effect that computes every pixel, such as noise, plasma, fire or ripples, start from this template: one fragment shader in plain WebGL 2, drawn within the user's FPS limit. Use its script in place of the script of the template above, with the same HTML and CSS. A shader animation changes in every frame, so it draws on every frame that the FPS limit allows. Like the template above, it needs no `setPaused` handler: the `requestAnimationFrame` loop stops by itself while the wallpaper is paused.

Three parts matter for a wallpaper that runs for days:

- **Wrapped time**: GPU floats lose precision as the time grows. After a day of running, an unwrapped time only advances in steps of about 8 ms, and after a week in steps longer than a frame, so the animation stutters. The template wraps the time every hour. Let everything that depends on time repeat within the hour, as the example does, or the animation jumps once per hour.
- **Context loss**: a driver reset, sleep or a switch between GPUs on a laptop can lose the WebGL context. The two event handlers let it come back; without them, the wallpaper stays black until it is applied again. Create everything on the GPU in `setup()`, and set the viewport and the uniforms in `run()`, so that a restored context gets them too.
- **Render scale**: the cost of a shader grows with the number of pixels. `RENDER_SCALE = 0.5` renders a quarter of the pixels and lets CSS stretch the canvas, which suits soft effects such as noise and gradients.

To use settings, add `applyUserProperties` to the listener as in the template above, keep the values in `settings` and pass them to the shader as uniforms in `run()`. Values of color properties are three numbers between 0 and 1, which a shader can use as they are.

```html
<script>
const canvas = document.getElementById('canvas');
const gl = canvas.getContext('webgl2');
const RENDER_SCALE = 1; // 0.5 renders a quarter of the pixels, stretched by CSS

const settings = {
    fps: 30 // a safe limit until Wallpaper Engine reports the user's setting
};

window.wallpaperPropertyListener = {
    applyGeneralProperties: function (properties) {
        if (properties.fps) {
            settings.fps = properties.fps;
        }
    }
};

// One triangle that covers the screen, built from the vertex number: no buffers needed
const vertexSource = `#version 300 es
void main() {
    vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

const fragmentSource = `#version 300 es
precision highp float;
uniform float time;      // seconds, wrapped every hour
uniform vec2 resolution; // canvas size in pixels
out vec4 color;
void main() {
    vec2 uv = gl_FragCoord.xy / resolution;
    // Your effect goes here. It runs for every pixel of every frame, so keep it simple.
    // One cycle every 10 seconds repeats exactly within the hour, so the wrap does not show.
    color = vec4(0.5 + 0.5 * cos(6.2831853 * time / 10.0 + uv.xyx * 3.0 + vec3(0, 2, 4)), 1.0);
}`;

let timeLocation, resolutionLocation;

function compile(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        console.error(gl.getShaderInfoLog(shader)); // shown in the DevTools console
    }
    return shader;
}

// Creates everything on the GPU, and again after a lost context comes back
function setup() {
    const program = gl.createProgram();
    gl.attachShader(program, compile(gl.VERTEX_SHADER, vertexSource));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fragmentSource));
    gl.linkProgram(program);
    gl.useProgram(program);
    timeLocation = gl.getUniformLocation(program, 'time');
    resolutionLocation = gl.getUniformLocation(program, 'resolution');
}
canvas.addEventListener('webglcontextlost', function (event) {
    event.preventDefault(); // lets the browser restore the context
});
canvas.addEventListener('webglcontextrestored', setup);
setup();

function resize() {
    // CSS pixels without devicePixelRatio, scaled by RENDER_SCALE
    canvas.width = Math.round(window.innerWidth * RENDER_SCALE);
    canvas.height = Math.round(window.innerHeight * RENDER_SCALE);
}
window.addEventListener('resize', resize);
resize();

let last = performance.now() / 1000;
let fpsThreshold = 0;

function run() {
    window.requestAnimationFrame(run);

    const now = performance.now() / 1000;
    // Time since the browser's last frame, for the FPS check only;
    // clamped because the clock jumps after a pause
    const dt = Math.min(now - last, 1);
    last = now;
    const interval = 1 / settings.fps;
    fpsThreshold += dt;
    if (fpsThreshold < interval) {
        return;
    }
    fpsThreshold %= interval;

    // Set the viewport and every uniform here, so that a restored context gets them too
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform2f(resolutionLocation, canvas.width, canvas.height);
    gl.uniform1f(timeLocation, now % 3600); // wrapped every hour to keep float precision
    gl.drawArrays(gl.TRIANGLES, 0, 3);
}
window.requestAnimationFrame(run);
</script>
```

## 8. Checklist

Before you hand code to the user, and when you review a wallpaper, check that:

- The wallpaper does work only when something changes: nothing is drawn while nothing changes, every animation loop applies the user's FPS limit, CSS animations only animate `transform` and `opacity`, nothing new is created in each frame, assets are sized for the screen, nothing polls, and memory does not grow over time.
- No pixels are computed in JavaScript. Animation loops use no canvas `shadowBlur` or blur filter and rebuild no SVG paths, canvas shapes of the same style are drawn together, particle counts have a fixed maximum, and no full-screen gradient is animated with `background-position`. Shaders get a wrapped time, and a lost WebGL context is restored (section 7, "Full-screen shader").
- Where the code departs from these performance practices because the user wanted it that way, you explained what it costs and offered a cheaper alternative.
- Every file the wallpaper needs is in the project folder and referenced with a relative path, none starting with `/`. Nothing is loaded from a CDN or a web font service, and the wallpaper is complete without network access. Requests to web APIs are optional extras that are rare, time out and fail gracefully.
- Settings are user properties, not controls on the wallpaper, unless the user insisted on on-screen settings.
- `window.wallpaperPropertyListener`, the audio and media listeners and `window.wallpaperPluginListener` are created once, at the top level, while the page loads, and every property is checked with `if (properties.key)` before use.
- Nothing reads a setting only once at startup, and nothing reloads or navigates the page.
- Color values are converted from three numbers between 0 and 1; combo values are compared as strings.
- File paths get `file:///` in front, empty values have a fallback, and paths from `wallpaperRequestRandomFileForProperty` are escaped.
- Audio values are scaled to the loudest recent value (or at least clamped) and eased between updates, and drawing happens in a `requestAnimationFrame` loop, not only in the audio listener.
- The user's FPS limit is applied, with 30 FPS until the setting arrives, and positions are calculated from the current time (or eased by the time since the last drawn frame), not by adding up `dt`.
- Canvases use `window.innerWidth` and `window.innerHeight` without `devicePixelRatio`, follow `resize` and work at any aspect ratio.
- Videos are WebM, and audio files are not AAC.
- Nothing depends on the keyboard, the right mouse button, the mouse wheel, touch, `dblclick` or `mouseleave`, and there are no links, iframes or `window.open()` calls. Nothing changes the URL of the page: no anchors, and routers keep the route in memory.
- Timer callbacks get their arguments through closures, not through extra `setTimeout` or `setInterval` arguments.
- `localStorage` keys start with a name unique to the wallpaper.
- `transform` and `filter` are not set on the `<html>` element.
- No property uses a key that Wallpaper Engine reserves, such as `volume`.
- Sound starts only after the user's volume has arrived.
- If you explained how to import the wallpaper, you warned the user to put the HTML file into a folder of its own first, not on the desktop or in Downloads (section 2, step 2).
- `project.json` was edited only while the project was closed in the editor, and has only the keys listed in section 1, with allowed values: `tags` holds exactly one genre from the list, the age rating keys match each other, and `type`, `file`, `preview`, `version`, `workshopid` and `workshopurl` are untouched. You told the user which genre and age rating you set.
- Every image layout element was imported in the editor, and its file is at most 1000 x 1000 pixels and 1 MB (section 6).
- You did not publish or upload anything yourself: the wallpaper is published through the Wallpaper Engine app.

## 9. Suggest what the user may not know

Many users do not know everything Wallpaper Engine offers. When it fits their wallpaper, point out features that would make it better for the people who will use it, in a friendly way and without pushing:

- Finish what the user asked for first. Then add at most two or three suggestions, each with one sentence on what it brings.
- Only suggest what fits this wallpaper, and do not repeat a suggestion the user has turned down.
- Implement a suggestion only when the user wants it, except for the small polish described below.

Good candidates:

- **Translations**: Wallpaper Engine is used around the world. Property titles and combo labels can be translated (section 6, "Translations"), and the text that the wallpaper shows itself can follow the language selected in Wallpaper Engine through `properties.language` in `applyGeneralProperties` (section 5.1). If translating into every language is too much, the most used ones are a good start (section 6, "Most used languages").
- **Settings**: colors, speeds, sizes, texts and images that users would like to change can become user properties (section 6) instead of fixed values.
- **A tidy property list**: groups, titles, dividers and descriptions (section 6, "Layout elements"), and display conditions that hide options that do not apply.
- **Reacting to the desktop**: an audio visualization or audio-reactive effects (section 5.3), the song that is playing (section 5.4), a calmer version for the screensaver (section 5.5) and RGB lighting (section 5.6).
- **Smoother audio visualizations**: when a visualization draws the raw audio values, offer automatic gain, so the bars use the full height whatever the volume settings of the computer, and smoothing, so they move fluidly instead of jumping about 30 times per second (section 5.3). The template in section 7 already does both.

Small polish you can do without asking, whenever you create user properties anyway: give them clear titles, sensible defaults and a logical order; once there are more than a handful, put related ones into groups or under titles; and add a short description where an option needs explaining. Use dividers sparingly. Tell the user what you organized and how.

## 10. Full documentation

- Overview: https://docs.wallpaperengine.io/en/web/overview.html
- Creating a web wallpaper: https://docs.wallpaperengine.io/en/web/first/gettingstarted.html
- The web wallpaper environment: https://docs.wallpaperengine.io/en/web/first/environment.html
- User properties: https://docs.wallpaperengine.io/en/web/customization/properties.html
- Display conditions: https://docs.wallpaperengine.io/en/web/customization/displaycondition.html
- Wallpaper translation: https://docs.wallpaperengine.io/en/web/customization/localization.html
- Audio visualization: https://docs.wallpaperengine.io/en/web/audio/visualizer.html
- Media integration: https://docs.wallpaperengine.io/en/web/audio/media.html
- FPS limiter: https://docs.wallpaperengine.io/en/web/performance/fps.html
- RGB hardware: https://docs.wallpaperengine.io/en/web/api/rgb.html
- Corsair iCUE functions: https://docs.wallpaperengine.io/en/web/api/icue.html
- Debugging: https://docs.wallpaperengine.io/en/web/debug/debug.html
- wallpaperPropertyListener: https://docs.wallpaperengine.io/en/web/api/propertylistener.html
- Utility functions: https://docs.wallpaperengine.io/en/web/api/utilities.html
- Publishing a wallpaper: https://docs.wallpaperengine.io/en/scene/first/publishing.html
