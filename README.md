# Wallpaper Engine Maker

把插画做成可编辑的 Wallpaper Engine 动态壁纸。这个 AI 技能把制作步骤、Python 脚本、SceneScript 和 Web 模板放在一起，既能从一张图开始，也能接手已有工程。

![拾星动态预览，人物眨眼，发梢和围巾随风摆动，手掌托着星星](docs/starlight.gif)

**《拾星 · Starlight》** 使用仓库自带的 [分层素材与配方](assets/scene-templates/starlight/recipe.json) 生成。17 个图层组成一个原生 Scene，眨眼、发丝风力、呼吸幅度、肢体摆幅和光点漂移可以分别调节。

## 可以做什么

| 任务 | 制作方式 | 从这里开始 |
| --- | --- | --- |
| 让插画动起来 | 用蒙版限制发梢和衣料的运动范围，用眼部帧做眨眼，按肩、肘、腕的层级控制手臂 | [原生 Scene](references/scene-creation.md) · [拆层与补图](references/character-layering.md) |
| 给桌面加音乐交互 | 在 Web 模板中接入音频环、时钟、媒体信息、粒子和点击涟漪 | [Web 制作](references/web-creation.md) · [效果配方](references/recipes.md) |
| 检查已有壁纸 | 读取项目类型、可调属性和图层结构，列出或解包有权使用的 `scene.pkg` | [工程结构](references/scene-wallpaper.md) |
| 预览和排查问题 | 检查材质、贴图、效果依赖和控制器，在 Windows 上用独立窗口采样 | [构建与验收](references/scene-creation.md#引擎实测与导入) |

## 作为 AI 技能使用

把仓库根目录放入助手的技能目录，保留文件夹名 `wallpaper-engine-maker`，让 [SKILL.md](SKILL.md) 位于该文件夹第一层。在 Windows 上使用 Codex 时，可将仓库克隆到 `$HOME\.codex\skills\wallpaper-engine-maker`。已有同名技能时先备份或比较版本。

准备好有权使用的插画后，可以这样提出需求。

> 用 $wallpaper-engine-maker 把这张插画做成原生 Scene 壁纸。让角色自然眨眼，发梢随风轻摆，手腕带动手里的信封。保留原图，输出可编辑工程和预览。

> 用 $wallpaper-engine-maker 做一张 Web 壁纸。在画面右侧加音频环和时钟，播放音乐时显示曲名与歌手，点击时泛起涟漪。为每个效果提供独立开关。

## 在本地跑通《拾星》

在仓库根目录使用 Python 3.10 或更高版本。示例自带分层 PNG，生成和检查工程时无需启动 Wallpaper Engine。

```powershell
python -m pip install "Pillow>=10" numpy
python scripts/scene_builder.py assets/scene-templates/starlight/recipe.json output/starlight
python scripts/scene_validator.py output/starlight
python scripts/we_tool.py inspect output/starlight
```

成功后，使用 Wallpaper Engine 编辑器打开 `output/starlight/project.json`。构建器会保留已有目录。再次运行时请换一个新的输出路径。

如果只有一张图，可以先用下面的命令预览缓慢推近和光点漂移。

```powershell
python scripts/scene_builder.py "picture.jpg" output/first-scene
```

## 人物动画与依赖

- [眨眼](references/eye-animation.md)需要定位眼睛并准备眼部帧。[发丝](references/hair-animation.md)可以用局部风场控制，[肢体](references/body-animation.md)可按图层枢轴联动。运动幅度越大，越需要补齐遮挡区域。
- [骨骼辅助](references/character-rigging.md)可以生成关节和权重参考图。新建 Puppet Warp 网格、绑定骨骼和调整最终权重仍需在编辑器中完成。
- 点选分割和智能补图需要 `onnxruntime` 以及本地兼容的 SAM 2.1 和 LaMa 模型。仓库不附带模型权重。
- Windows 独立窗口取帧需要 `pywin32` 和正在运行的 Wallpaper Engine。文件校验只检查工程结构，最终效果请以引擎预览为准。

Web 模板在 [assets/starter](assets/starter/) 中。复制到新目录后，补入自己的 `bg.jpg`，按 [Web 制作指南](references/web-creation.md) 配置属性。媒体信息的可用性取决于播放器及系统媒体会话。
