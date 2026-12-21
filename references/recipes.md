# 配方：用 Web 壁纸复刻「星浴」类可自定义插画壁纸

面向 `wallpaper-engine-maker`。先读 `ai-reference.md` 的第 1、4、5、6、7 节，再照这里动手。

## 0. 工坊样本观察（本机 242 个订阅）

- 类型：`scene` 146、`video` 78、`web` 13、预设/快照 5。即"插画 + 可自定义动态"的主流形态是 scene（分层图层 + 效果栈），video 是纯循环视频。
- web 壁纸在本机样本里承担的是：趣味/工具型（小游戏、时钟、粒子染色、音频响应）。它们全部把配置放进 `general.properties`（bool/slider/color/combo/textinput/file/directory），用 `window.wallpaperPropertyListener.applyUserProperties` 读取，以 `index.html` 为入口。
- 制作原生人物动画优先读 [Scene 制作](scene-creation.md)。本页讨论 Web 表现。

## 1. 单张插画能做的效果（全部 web 可做）

| 效果 | 做法 | 成本 |
|---|---|---|
| 呼吸起伏 | 底图容器 `transform: translateY + scale + rotate`，几个正弦叠加 | 极低（合成层） |
| 头发/水面漂浮感 | 叠加 2–3 张半透明纹理（水波线、光斑）做反向慢速漂移 | 低 |
| 水面反光/波纹 | Canvas 画 30–60 条细弧线循环摆动；或 WebGL 全屏片段着色器做 uv 波纹（`RENDER_SCALE 0.5`） | 中 |
| 星光粒子 | Canvas 单路径批量 `arc` + 一次 `fill()`，≤ 120 个 | 低 |
| 点击涟漪 | `click` 事件推入 ripple 列表，1.4 s 扩散淡出 | 低 |
| 音频可视化环 | 64 段柱绕圆心排布，取 `(audio[i]+audio[i+64])/2`，自动增益 + 升快降慢 | 低 |
| 时钟/日期 | DOM 文本，分钟变化才改 `textContent`（不触发 canvas 重绘） | 极低 |
| 媒体信息卡 | `wallpaperRegisterMedia*Listener` 四个监听器；封面 `data:` URL；停止播放/无标题时隐藏 | 低 |
| 鼠标视差 | `mousemove` 改少量 `translate`，平滑逼近 | 低 |

### 单张图需要准备的额外素材

- **眨眼**：需要上眼皮贴片（从原图另切的眼睑图 + 遮挡），或原图上下眼皮本身就是分层的。硬画会出戏。
- **四肢/领带/头发摆动**：需要对应部件单独图层（或重绘被遮住的底）。
- 可用 [拆层脚本](character-layering.md) 制作部件与补图，检查边缘后在 Web 使用。

## 2. 起手模板

`assets/starter/` 是一个可运行的完整骨架（对照官方规范写好）：呼吸、摇摆、粒子、点击涟漪、音频环、时钟、媒体卡片、FPS 限帧、静帧跳过、属性监听。使用：

1. 复制整个 `assets/starter/` 为新项目文件夹（例如 `<workspace>/my-wallpaper/`）。
2. 放入底图并命名 `bg.jpg`（4K 屏建议长边 ≥ 3840，压缩到 1–3 MB 以内；不要用 PNG 巨图）。
3. 改 `<title>`、`#clock`/`#media` 的位置与配色；要改效果就在 `drawRing / drawParticles / applyBreath` 里调整。
4. 新增属性：在 `assets/starter/properties.snippet.json` 的 `properties` 里加条目（order 递增），代码里在 `applyUserProperties` 加 `if (properties.<key>)` 分支，并让 `settings` 默认值与属性默认值一致。
5. 新增/改名了 HTML 主文件时，把 `project.json` 的 `file` 跟着改。

## 3. 属性写法速查（完整规则见 ai-reference §6）

- `bool`：`"value": true`；`slider`：整数写 `"fraction": false`（无 `precision/step`），小数写 `"fraction": true, "precision": N+1, "step": 10^-N`；`color`：`"r g b"`（0–1 浮点字符串，代码里 `Math.ceil(c*255)`）；`combo`：`options: [{label,value}]`，value 一律字符串，代码比较用 `=== '2'`；`textinput`；`file`/`directory`（有 `fileType`；directory 必带 `mode: ondemand|fetchall`）。
- 布局元素：`group` / `groupend` / `title` / `text` / `divider` / `image`（仅 `assets/` 下 ≤1000px ≤1MB）。
- `condition` 显示条件：`"sds.value && breath.value"`，支持 `== != < > <= >= && || !`、字符串/数字字面量、括号；隐藏不代表不下发值，代码里仍要自己判断依赖。
- 保留 key 不可用：`volume`、`rate`、`alignment*`、`cameraparallax`、`schemecolor`、`audioprocessing`、`alignmentfliph`、`wec_*`、`wcc_*`；音量滑块用 `musicvolume` 之类。
- 发布后永不重命名/删除已有 key（用户设置按 key 存）。新功能只加不删。
- 改 `project.json` 必须先在编辑器里 **File → Quit**；编辑器保存时会用旧副本覆盖你的手改。

## 4. 音频 / 媒体 / 时间 的坑

- 音频回调约 30 次/秒，数值是线性音量不是 dB：多数声音很小，可能远超 1；全部按模板那样用 `peak` 自动增益 + `Math.sqrt` + 限幅 + 平滑，否则要么几乎不动要么爆顶。
- 桌面生效需要 `project.json` 的 `general.supportsaudioprocessing: true`：编辑器在预览期间检测到注册了 `wallpaperRegisterAudioListener` 才会写入——先在编辑器里跑预览，再 `File → Save` 保存一次，然后重新 Apply Wallpaper。不要手写这个标志。
- 媒体信息来自系统 SMTC（Windows 10 1809+，WE 设置里需开启 Media integration）；不告诉来源应用；封面是低分辨率小图；`thumbnail` 可能以 `,` 结尾表示无封面；timeline 很多播放器不给，进度条要自己按 `performance.now()` 推进。
- 暂停：`setPaused(true)` 时 WE 会冻结 rAF/CSS 动画/文档内 audio、video；脱离文档的 `new Audio()` 不会停，要自己处理。`performance.now()` 在暂停期间继续走，所以所有 `dt` / `elapsed` 都要 clamp。
- `setInterval/setTimeout` 不转发多余参数，用闭包。
- 不能用键盘、右键、滚轮、双击、触摸；`click` 每次都是单击；鼠标移动在任意窗口上都收得到。
- `devicePixelRatio` 恒为 1，画布直接 `innerWidth/innerHeight`，不要乘。
- 离线：禁止 CDN/Google Fonts/远程 `src`；字体、库、图片、视频全部放项目文件夹，用相对路径（不要 `/xxx` 开头）。

## 5. 测试与交付流程

1. 代码写好后用 `python scripts/we_tool.py inspect <项目目录>` 自检：属性表是否成对（代码里每个 key 都在 JSON 里、JSON 里每个 key 都有处理）、web notes 是否报告远程资源/根路径。
2. 用户侧：WE 编辑器 → 新建壁纸 → 把 HTML 文件拖进去（或选文件夹）→ 检查导入列表只有壁纸自己的文件 → OK。编辑器预览保存会重启预览。
3. `文件 → 应用壁纸` 到桌面实测（编辑器预览永远有音频数据，桌面才测得出 `supportsaudioprocessing`；DevTools 也只连桌面）。设置 → 常规 → 开发者 → 打开 DevTools。
4. 预览图：方图，JPG/PNG 自动居中裁切到 ≤1024；或动画 GIF（方形 ≤256×256、≤1 MB、最好 <500 KB）。
5. 发布只能在 WE 编辑器里：`创意工坊 → 分享壁纸到创意工坊`。不要用 steamcmd / Steamworks / Web API 或任何脚本上传（封号）。`project.json` 的 `tags` 只能有**一个**合法 genre（如 `Anime`、`Sci-Fi`、`Unspecified`…），`contentrating` 与 `ratingsex/ratingviolence` 要匹配；`type/file/preview/version/workshopid/workshopurl` 不手写。
6. 收尾：项目文件夹里清掉 `.git`、测试图、临时文件（所有文件都会上传，总计 <1024 MB）。

## 6. 写描述 / 署名

- 用他人插画：写明画师与原作链接，遵守原画师对二次使用/转载的要求（例如星浴作者注明 pixiv 用户 145944 / 作品 104001022）。
- description 可放 [Markdown 子集](ai-reference.md §6 Formatting)（粗体、斜体、链接）；不要放 HTML 标签（订阅者会看到纯文本）。
