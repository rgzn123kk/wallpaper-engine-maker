---
name: wallpaper-engine-maker
description: 制作和改造 Wallpaper Engine（WE）原生 Scene 或 Web 动态壁纸。适用于从插画拆层、人物眨眼、头发飘动、肢体联动、Puppet Warp 骨骼辅助、SceneScript、音频可视化、心形或圆形音频光环、音乐频谱、时钟、媒体信息、点击涟漪、自定义属性，以及检查 project.json、scene.pkg 和创意工坊壁纸。Use for Wallpaper Engine scene and web wallpapers.
metadata:
  version: "2.2.1"
  short-description: Wallpaper Engine 原生 Scene 人物动画、音频光环与 Web 壁纸制作
---

# Wallpaper Engine 动态壁纸制作

按用户指定的格式交付。人物、局部风动、图层联动优先原生 Scene。以 HTML、桌面媒体卡、音频面板和 Canvas 为主时优先 Web。只有视频时可检查媒体入口和项目属性。所有相对路径从本技能目录算起，输出写到用户工作区的新目录，包含空格的路径用引号包住。

## 原生 Scene

先读 [素材适用性判定](references/material-eligibility.md) 和 [制作和验证](references/scene-creation.md)。制作前查看用户素材，按“适合加 · 可用通用 / 程序化素材”“适合加 · 必须原创或取自原画”“不适合加 · 直接放弃”给每个候选元素分类，同时记录“元素 / 加或不加 / 来源 / 理由”决策表。内部状态可使用 `direct_reuse`、`reuse_after_cleanup`、`original_required`、`reject`。没有通过判定的素材不能进入最终工程，判定不加的元素不能留下图层、贴图、脚本、属性或说明文字残留。识别遮挡、关节、左右眼范围与发束方向。由你标注实际像素坐标并执行脚本，避免让用户手写配方。取样图缩放过时先换算回原图。

- **快速**。一张图可直接用 `python scripts/scene_builder.py "picture.jpg" "out"` 生成缓慢推近和光点漂移。用户需要单张图的局部动效时用 [分层和蒙版](references/character-layering.md) 的 `flows`。
- **音频光环**。人物动画和音乐交互可以在同一原生 Scene 中完成。读 [光环制作](references/audio-ring.md)，根据留白和画面主色选择位置、大小和配色。构建时用 `--ring heart` 加樱花心形频谱、节拍信封与星芒、时钟、媒体和涟漪，或用 `--ring circle` 加圆形频谱。已有本工具生成的基础工程用 `scene_ring.py` 另存后添加。
- **精细**。根据 [拆图、选区与补图](references/character-layering.md) 创建配方。按需读 [眨眼](references/eye-animation.md)、[头发](references/hair-animation.md) 和 [肢体联动](references/body-animation.md)。先检查生成的图层，再构建工程。现成透明部件只有在素材判定表允许时才能直接引用。动画关键部件没有可靠的同姿态素材时，按原创部件重建，不要用拉伸、镜像或拼贴伪造状态。
- **高级**。多段手臂和腿可直接用父子枢轴联动。需要原生网格、骨骼或已有 Puppet 时读 [骨骼与权重](references/character-rigging.md)。新建 Puppet 网格和最终权重需要编辑器。脚本接口和绑定见 [SceneScript](references/scenescript.md)。
- **交付**。给出可编辑工程目录、属性、实际完成的检查和仍需处理的接缝或遮挡。能使用 WE 时用独立窗口验证自己生成的项目，避免切换桌面。区分文件检查、引擎预览和编辑器保存结果。

内置[《樱花心语》人物配方](assets/scene-templates/sakura/recipe.json)演示眨眼、发丝风场、双手与信封联动、花瓣漂移。带音频频谱、时钟、媒体信息和点击涟漪的完整工程见 [GitHub 发布页](https://github.com/rgzn123kk/wallpaper-engine-maker/releases/tag/v2.0.0)。构建人物示例时使用新的输出路径。

```powershell
python scripts/scene_builder.py assets/scene-templates/sakura/recipe.json "out" --ring heart
python scripts/scene_validator.py "out"
```

## Web

读 [Web 制作](references/web-creation.md) 和 [官方 Web 参考](references/ai-reference.md) 对应章节。§1–2 导入和发布，§4–5 脚本和 API，§6 属性，§7 模板，§8 验收。复制 `assets/starter/`，补齐 `bg.jpg`。音频环、媒体、时钟与交互参考 [配方](references/recipes.md)。保持本地资源、顶层监听器、限帧和暂停处理。

## 检查现有工程和工坊包

- `python scripts/we_tool.py inspect "目录"` 检查 Scene、Web 或 Video，`props` 仅列属性。多个项目可逐个检查并汇总。
- `python scripts/we_tool.py list "scene.pkg"` 查看文件，`unpack "scene.pkg" "新目录"` 解出内容。[场景和包结构](references/scene-wallpaper.md) 解释对象、效果和绑定。检查第三方包时只读分析，先核对来源和依赖。
- 本地工程通常在 `steamapps/common/wallpaper_engine/projects/myprojects`，工坊在 `steamapps/workshop/content/431960`。Steam 库可从 `steamapps/libraryfolders.vdf` 定位。修改已有工程时保留可回滚副本，避免与正在保存的编辑器冲突。
- 仅在有权使用的范围内复用素材。发布由用户在编辑器完成。
