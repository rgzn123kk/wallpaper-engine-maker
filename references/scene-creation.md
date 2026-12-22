# 原生二维场景

## 运行条件和交付边界

- 检查和解包的 `we_tool.py` 保持标准库可用。制作脚本用 Python 3.10+、Pillow 10+。局部流场和骨骼权重另用 NumPy，点选分割和智能补图用 ONNX Runtime，Windows 窗口取帧用 pywin32。依任务选择现有环境，缺库时可在项目旁单独建虚拟环境。检查工作区的 `.we-env/Scripts/python.exe` 是否已具备所需包。
- 所有命令从本技能根目录运行。输出路径指向工作区的新目录，实际执行时换成绝对路径。输入配方里的路径相对配方目录。工程与原素材、测试帧分开。换版本用新目录。
- 构建器生成二维图层工程。图像层使用可编辑 PNG、材质、模型和未压缩 RGBA 贴图，频谱条共用模型，时间和媒体使用原生文本层。入口为 `project.json`，场景为 `scene.json`。人物 PNG 会裁去透明区，枢轴仍用原画坐标。无需发布或打包就能预览。不要把已经导出的工程目录当作 `layers.json` 工作目录使用。
- 贴图写入器针对本机 WE 2.9.74 样本中的 `TEXV0005 / TEXI0001 / TEXB0003` 单级 RGBA8888。换版本先跑样例。编辑器重新导入或压缩纹理后用引擎复核，原始字节检查只适用于构建器的直接输出。

## 按输入选择命令

```powershell
python scripts/scene_builder.py "illustration.png" "scene-quick" --preset calm
python scripts/scene_builder.py "recipe.json" "scene-fine"
python scripts/scene_builder.py "prepared" "scene-reviewed"
python scripts/scene_builder.py "recipe.json" "scene-music" --ring heart
python scripts/scene_validator.py "scene-reviewed"
python scripts/we_tool.py inspect "scene-reviewed"
```

- 图片走快速模式，生成微幅推近和漂移光点。配方可覆盖原图以外的任何组件，基础层默认静止。需要不加光点的纯画面时配方只写 `source` 和 `base`，如 `{"source":"bg.png","base":{"motion":"zoom"}}`。
- [音频光环](audio-ring.md)支持以上三种输入。可在配方顶层指定 `audio_ring`，或用 `--ring` 覆盖。未指定时保持原效果。
- [配方和蒙版](character-layering.md) 可先制备，或直接交给构建器。直接使用模型时给 `scene_builder.py` 传 `--models "…/wallpaper_engine/assets/datasets"`。已处理目录通过 `layers.json` 的 `preset` 选择风格。`calm`、`natural`、`breeze` 分别偏静、日常、风感强，图层显式数值优先。
- 自定义属性随场景生成。`eyeblink` 控制眨眼，`hairpower` 控制发丝与风场，`limbpower` 控制摆幅，`breathpower` 控制升降和推近，`driftpower` 控制光点。强度为百分比，默认 100。父层运动会继续传给关闭局部动作的子层。
- 运行 `scene_validator.py` 验证背景范围、ID、材质、贴图字节、效果依赖和控制器引用。失败先修配方或工作图层并重新构建。此检查器只覆盖本技能的工程格式。其他现有项目用 `we_tool.py inspect`。

## 引擎实测与导入

用正在运行的 Windows 版引擎验证可信的本次产物。找到含 `wallpaper64.exe` 的安装目录。以下示例假设 `$we` 已设成该目录，测试帧会留在单独文件夹。

```powershell
python scripts/scene_preview.py "scene-reviewed" "frames" --engine "$we" --seconds 6 --width 960 --fps 20 --offscreen
```

工具使用 [官方命令行](https://help.wallpaperengine.io/en/functionality/cli.html) 的 `-playInWindow`，仅关闭本次命名窗口。`--offscreen` 把窗口移至屏幕外。输出逐帧 PNG 和 `preview.json`。取帧频率受画面捕获和磁盘速度影响，实际 GPU 占用和渲染 FPS 需另测。检查取帧是否全黑、相邻帧是否变化、新日志有无脚本或着色器报错。其他壁纸也可能同时写日志。显卡驱动不支持抓帧时用编辑器预览。没有运行中的 WE 时仍可完成构建和静态检查，标注未实测的项目。

1. 在独立窗口检查完整周期和眨眼前后。只检查已经通过“先判断是否适合眨眼”门槛的眨眼元素。放大眼角、发根、指尖与关节，注意补图空洞、贴片穿插和画面边缘。检查睁眼、半闭、闭眼状态是否来自同一姿态，确认闭眼时没有原眼白、瞳孔、睫毛或高光残留。测试所有强度 0、100、200 与关闭眨眼。修不好就删除眨眼元素、脚本和 `eyeblink` 属性，不保留半成品。异常先修素材、底图和轴心，再调整时序。
2. 需要加入本地库时把工程文件夹复制至 `projects/myprojects/唯一目录名/`，保持 `project.json` 在该目录第一层。在编辑器里打开已有工程并预览，首次保存后再打开确认。只在用户要求加入库时写入，避免覆盖原项目或直接改工坊缓存。
3. 每张 3840×2160 的 RGBA8 约 31.6 MiB，运行中效果缓冲还会增加占用。优先合并静态层、裁小覆盖区、减少全屏效果，再在编辑器内评估压缩。测试暂停恢复、低帧率和目标宽高比。交付说明实际验证的分辨率。

底层对象结构参考 [scene 文件结构](scene-wallpaper.md)。编辑器操作见 [官方场景文档](https://docs.wallpaperengine.io/en/scene/overview.html)。
