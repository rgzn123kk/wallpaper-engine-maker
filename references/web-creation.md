# 制作或改造 Web 壁纸

### 1. 侦察

- 用户给了参考壁纸就走一遍 `python scripts/we_tool.py inspect "<壁纸目录>"`：看类型、属性表、scene 对象/效果或 web notes。
- 要做 Web 角色动画时，先准备透明部件和遮挡区。可共用 [拆层流程](character-layering.md)，输出后在 Web 中使用 PNG。
- 核对底图分辨率、图层、配色与署名。以目标屏幕为准，4K 项目尽量选长边 ≥3840 的原始图。

### 2. 搭骨架

1. 复制 `assets/starter/` 到新文件夹（放工作区或用户指定位置，如 `<workspace>/<壁纸名>/`）。
2. 放底图并命名 `bg.jpg`；改 `<title>`、HUD 位置、`settings` 配色。
3. 按需在 starter 上扩展；纯 WebGL 全屏效果（水波折射、噪声）改用 `ai-reference.md §7 Full-screen shader` 的骨架（时间按小时回绕、context lost 恢复、RENDER_SCALE）。
4. 属性：编辑 `properties.snippet.json` 的 `properties`（order 递增、key 全小写），并在 `applyUserProperties` 加对应分支，保证 `settings` 默认值与 JSON 默认值一致。规则详见 `ai-reference.md §6` 与 `recipes.md §3`。

### 3. 必须遵守的硬规则（摘自官方参考，详情回查原文）

- 发布由用户在编辑器中完成，交付项目文件和预览步骤。
- **`project.json` 只改允许的键**：`title`、`description`、`tags`（恰好 **一个** 合法 genre）、`contentrating` 与 `ratingsex/ratingviolence`（互相匹配）、`general.properties`、`general.localization`。不碰 `type/file`（除非主 html 改名）、`preview/version/workshopid/workshopurl`，不加其他键。
- 编辑器保存会覆盖外部修改。修改已打开的工程时先做独立副本，或在编辑器完全退出后操作。
- 外键：`file` 指向的 html 由应用在导入时写入；本地已有 `myprojects/<项目>` 可直接改其 `project.json` 加属性。
- **监听器只在脚本顶层注册一次**：`window.wallpaperPropertyListener`、`window.wallpaperRegisterAudioListener`、`window.wallpaperRegisterMedia*Listener`、`window.wallpaperPluginListener`。不要放进 `onload` / `DOMContentLoaded` / 定时器 / Promise / 组件 effect。
- **不刷新、不跳转**（`location.reload()`、改 `location`、`history.pushState`、`<a>` 链接、`window.open`、iframe 一律无效或有害）；单页路由用内存模式。
- **所有 `wallpaper*` API 直接调用**，不写存在性判断；只使用 `ai-reference.md §5` 列出的 API，不臆造。
- **离线可用**：所有脚本/字体/图片/视频在项目文件夹内，相对路径（禁止 `/` 开头）；不引 CDN、Google Fonts、远程 `<img>`。可选的联网数据只能 `fetch()` + 超时 + 失败回退。
- **性能优先**：每个 `requestAnimationFrame` 循环按 `applyGeneralProperties` 的 `fps` 限帧（未收到前 30）；没变化不重绘；不每帧 new 对象/渐变；不每帧 `shadowBlur` / `ctx.filter`；不同时动几十个以上 DOM 元素（多就上 canvas，再多上 WebGL 单次绘制）；不在 JS 里逐像素算（用片段着色器）；CSS 只动 `transform/opacity`，`backdrop-filter` 少用；`devicePixelRatio` 恒为 1，画布按 `innerWidth/innerHeight` 并响应 `resize`。
- **视频只支持 WebM（VP8/VP9/AV1）**；音频 MP3/OGG/WebM/FLAC/WAV，不支持 AAC/m4a、H.264 mp4。
- **属性系统**：颜色 `"r g b"`（0–1）；combo 值按字符串比较；保留 key 不可用（`volume`、`rate`、`alignment*`、`cameraparallax`、`schemecolor`、`audioprocessing` 等，音量 key 用 `musicvolume` 之类）；发布后不重命名/删除 key。
- **音频**：128 个线性音量值（0–63 左、64–127 右），约 30 次/秒；必须自动增益 + `Math.sqrt` + 限幅 + 升快降慢平滑（starter 已实现）。桌面生效要靠编辑器预览时保存一次写入 `general.supportsaudioprocessing`，不要手写该标志。
- **媒体信息（SMTC）**：封面 `data:` URL 且低清；`thumbnail` 以 `,` 结尾 = 无封面；timeline 常常没有；停止/无标题时隐藏卡片。
- **暂停与时间**：`setPaused(true)` 后 rAF 被挂起，`performance.now()` 继续走，所有 `dt/elapsed` 要 clamp；脱离文档的 `new Audio()` 不会自动停。
- **输入**：只有鼠标移动与左键单击；没有键盘/右键/滚轮/双击/触摸；设置项一律做成用户属性，不在壁纸上放控件（除非用户坚持）。
- **`<html>` 上不设 `transform/filter`**；`localStorage` key 加壁纸专属前缀；`setTimeout/setInterval` 多余参数不转发，用闭包。

### 4. 自检后再交付

1. `python scripts/we_tool.py inspect "<项目目录>"`：核对属性表 key 与代码一一对应、web notes 无远程资源/根路径/onload 注册告警。
2. 对照 `ai-reference.md §8 Checklist` 过一遍（性能、监听器、颜色转换、combo 字符串、音频增益、限帧、暂停、离线、`project.json` 合法性）。
3. 给用户交付：
   - 项目文件夹路径、需要替换的素材、新增/修改的属性 key 清单；
   - 导入步骤：WE 编辑器 → 把 html 拖到「创建壁纸」（**先把 html 单独放进文件夹**，别在桌面/下载目录里直接拖，避免把无关文件一起导进去）→ 检查导入文件列表 → OK；导入后编辑 `myprojects/` 里的副本；
   - 测试步骤：编辑器预览 → 文件 → 应用壁纸（桌面才测得出音频与媒体）→ 设置 → 常规 → 开发者 → DevTools；
   - 预览图要求（方图 ≤1024；动画 GIF 方形 ≤256×256 ≤1MB）与发布步骤（仅用户在应用内操作）；
   - 如用了他人插画：提醒在 description 写明画师与原作链接。
