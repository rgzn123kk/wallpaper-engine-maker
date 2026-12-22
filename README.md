# Wallpaper Engine Maker v2.2.1

心形预设默认联动频谱、信封和星芒。此前更新了[素材筛选](references/material-eligibility.md)、[人物拆层](references/character-layering.md)和[眨眼制作](references/eye-animation.md)指南，补充了如何判断素材能否复用、何时需要原创绘制，以及如何检查眼帧衔接。

把插画做成可编辑的 Wallpaper Engine 动态壁纸。这个 AI 技能把制作步骤、Python 脚本、SceneScript 和 Web 模板放在一起，既能从一张图开始，也能接手已有工程。

![未寄的信 · 樱花心语。女孩手捧信封，樱花飘落，心形频谱随音乐起伏](docs/sakura.webp)

**《未寄的信 · 樱花心语》** 是一幅可交互的 4K 原生 Scene 壁纸。女孩眨眼时，手中的信封随呼吸轻轻起伏。播放音乐，右侧心形频谱随节奏展开，曲名和歌手显示在时钟下方。点击画面，樱花会从涟漪中心绽开。

[下载完整工程（39.5 MB）](https://github.com/rgzn123kk/wallpaper-engine-maker/releases/download/v2.0.0/letter-in-bloom-sakura.zip) · [观看 14 秒配乐演示](https://github.com/rgzn123kk/wallpaper-engine-maker/releases/download/v2.0.0/letter-in-bloom-sakura.mp4) · [查看原图](assets/scene-templates/sakura/letter.webp) · [查看分层配方](assets/scene-templates/sakura/recipe.json)

完整工程包含 226 个图层和 19 项设置。解压后，用 Wallpaper Engine 编辑器打开 `letter-in-bloom-sakura/project.json`。演示视频使用预设的音频和点击事件。实际壁纸响应系统声音与鼠标操作，不会自动播放配乐。媒体信息和进度取决于播放器提供的数据。

## 可以做什么

| 任务 | 制作方式 | 从这里开始 |
| --- | --- | --- |
| 让插画动起来 | 用蒙版限制发梢和衣料的运动范围，用眼部帧做眨眼，按肩、肘、腕的层级控制手臂 | [原生 Scene](references/scene-creation.md) · [拆层与补图](references/character-layering.md) |
| 给原生 Scene 加音乐交互 | 在插画或分层工程中加入心形、圆形双声道频谱，按需开启时钟、媒体信息和点击涟漪 | [光环制作](references/audio-ring.md) |
| 制作 Web 音乐壁纸 | 在 Web 模板中接入音频环、时钟、媒体信息、粒子和点击涟漪 | [Web 制作](references/web-creation.md) · [效果配方](references/recipes.md) |
| 检查已有壁纸 | 读取项目类型、可调属性和图层结构，列出或解包有权使用的 `scene.pkg` | [工程结构](references/scene-wallpaper.md) |
| 预览和排查问题 | 检查材质、贴图、效果依赖和控制器，在 Windows 上用独立窗口采样 | [构建与验收](references/scene-creation.md#引擎实测与导入) |

## 作为 AI 技能使用

把仓库根目录放入助手的技能目录，保留文件夹名 `wallpaper-engine-maker`，让 [SKILL.md](SKILL.md) 位于该文件夹第一层。在 Windows 上使用 Codex 时，可用 PowerShell 执行下面的命令。已有同名技能时先备份或比较版本。

```powershell
git clone https://github.com/rgzn123kk/wallpaper-engine-maker.git "$HOME\.codex\skills\wallpaper-engine-maker"
```

准备好有权使用的插画后，可以这样提出需求。

> 用 $wallpaper-engine-maker 把这张插画做成原生 Scene 壁纸。让角色自然眨眼，发梢随风轻摆，手腕带动手里的信封。保留原图，输出可编辑工程和预览。

> 用 $wallpaper-engine-maker 做一张 Web 壁纸。在画面右侧加音频环和时钟，播放音乐时显示曲名与歌手，点击时泛起涟漪。为每个效果提供独立开关。

## 在本地构建《樱花心语》人物示例

仓库内的精简配方有 12 个图层，适合学习眼帧切换、局部发丝风场、双手与信封联动、花瓣漂移。v2.1.0 新增原生音频光环。下面的命令会在人物配方上叠加粉色心形频谱、时钟、媒体信息和点击涟漪。去掉 `--ring heart` 可单独构建人物。顶部演示的花朵点击特效和装饰由[定制完整版](https://github.com/rgzn123kk/wallpaper-engine-maker/releases/tag/v2.0.0)提供。

进入仓库根目录，使用 Python 3.10 或更高版本执行下列命令。示例自带分层 PNG，生成和检查工程时无需启动 Wallpaper Engine。

```powershell
python -m pip install "Pillow>=10" numpy
python scripts/scene_builder.py assets/scene-templates/sakura/recipe.json output/sakura --ring heart
python scripts/scene_validator.py output/sakura
python scripts/we_tool.py inspect output/sakura
```

成功后，使用 Wallpaper Engine 编辑器打开 `output/sakura/project.json`。构建器会保留已有目录。再次运行时请换一个新的输出路径。

如果只有一张图，可以用下面的命令生成带圆形频谱的壁纸。调整颜色、位置、频段数或给旧工程添加光环，请看[光环制作指南](references/audio-ring.md)。

```powershell
python scripts/scene_builder.py "picture.jpg" output/first-scene --ring circle
```

## 人物动画与依赖

- [眨眼](references/eye-animation.md)需要定位眼睛并准备眼部帧。[发丝](references/hair-animation.md)可以用局部风场控制，[肢体](references/body-animation.md)可按图层枢轴联动。运动幅度越大，越需要补齐遮挡区域。
- [骨骼辅助](references/character-rigging.md)可以生成关节和权重参考图。新建 Puppet Warp 网格、绑定骨骼和调整最终权重仍需在编辑器中完成。
- 点选分割和智能补图需要 `onnxruntime` 以及本地兼容的 SAM 2.1 和 LaMa 模型。仓库不附带模型权重。
- Windows 独立窗口取帧需要 `pywin32` 和正在运行的 Wallpaper Engine。文件校验只检查工程结构，最终效果请以引擎预览为准。

Web 模板在 [assets/starter](assets/starter/) 中。复制到新目录后，补入自己的 `bg.jpg`，按 [Web 制作指南](references/web-creation.md) 配置属性。媒体信息的可用性取决于播放器及系统媒体会话。

## 许可与素材

技能代码、脚本和配方采用 [MIT 许可证](LICENSE)。《樱花心语》的插画、衍生图像和预览素材不包含在代码授权中。原图文件标注为《【哲风壁纸】二次元-信封.webp》，画师署名与转载授权尚未核实。完整工程附带的 Noto Serif SC 字体按包内 `fonts/OFL.txt` 授权。
