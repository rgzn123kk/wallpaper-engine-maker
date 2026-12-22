# 拆层、补图与选区

开始拆层前先阅读 [素材适用性判定](material-eligibility.md)。选区只是技术操作，不能替代对素材用途、姿态、遮挡、画风、分辨率和授权的判断。尤其是眼睛、嘴、眉毛和其他表情部件，先确认它们是同一姿态的成套状态，或者把它们标为 `original_required`。

## 设计配方

坐标都基于 EXIF 方向修正后的原图，左上为 (0,0)，x 向右，y 向下。部件使用整张画布或附 `at:[left,top]` 的紧裁 RGBA PNG。遮挡物背后的身体、头皮、袖口与背景需要延伸到最大摆幅。先保留原图，输出到新目录。

- `source` 是原图或不含活动部件的干净底图。`background` 可指定同尺寸补完底图。`layers` 从后往前绘制，底层标识为 `background`。`id` 用小写英文字母开头，后接小写字母、数字、下划线，最长 48 字符，保持唯一。`parent` 只控制跟随，不改变绘制顺序。
- `file` 引用已经分离的部件，源图中的重复部分需在底图上预先移除。无 `file` 时，按选区从 `source` 切出部件。默认把所有切出区合并后用 LaMa 补一次，指定 `background` 时直接用它。`cut:false` 保留原图，用于刻意覆盖的贴片。原位摆动会产生重影时应换成干净底图。
- 选区三选一。`mask` 是同尺寸的灰度 PNG，白色选中。`polygon` 是至少三个点的多边形。`box` 和 `points` 使用 SAM 2.1，可组合，框按 `[left,top,right,bottom]` 填写，点为 `[x,y,1]` 前景或 `[x,y,0]` 排除。`invert` 可反选，`expand` 向外扩张或向内收缩最多 20 px，`feather` 以像素为单位，默认 0.6。眼睛的 `box` 只定义贴片区域。
- `motion` 可用 `static / breath / zoom / limb / hair / open / half / closed / drift`。固定图层也可以有父层。与画布边缘相接的活动图层可设置 `bleed` 令边界像素延伸到画外，例如 12 px，适合衣角和身体。复杂纹理应画出真实延伸部分。避免把整张画面的 `zoom` 用在需要固定像素对齐的角色背后。

以下演示单张图配方，坐标假设 1280×720，须针对新图重标。复杂遮挡优先改用手工修过的文件。示例中的头发留在原图，以局部形变处理。

```json
{
  "source": "portrait.png",
  "title": "晚风",
  "layers": [
    {"id":"sleeve","points":[[879,540,1],[690,485,0]],"box":[780,460,1020,691],
     "motion":"limb","pivot":[806,501],"degrees":2.5,"period":5.2}
  ],
  "eyes": [{"box":[590,289,658,334]},{"box":[695,287,764,332]}],
  "flows": [
    {"id":"bangs","polygon":[[777,198],[875,212],[925,435],[846,417]],
     "root":[814,212],"tip":[885,413],"pixels":5,"feather":9}
  ]
}
```

## 本地模型与复核

Windows 版 WE 的 `assets/datasets` 可能含 `sam2.1_hiera_tiny.encoder.onnx`、`sam2.1_hiera_tiny.decoder.onnx` 和 `inpainting_lama_2025jan.onnx`。只读取本机可用模型，脚本走 CPU，项目不复制模型。没有模型时可用透明层、手画蒙版、补好的 `background` 和眼皮 PNG。也可用编辑器的 [前景分离](https://docs.wallpaperengine.io/en/scene/image-preparation/foreground-separation.html) 与 [角色拆分](https://docs.wallpaperengine.io/en/scene/image-preparation/character-sheet.html)。

```powershell
python scripts/mask_generator.py "recipe.json" "masks" --models "$we/assets/datasets"
python scripts/layer_prepare.py "recipe.json" "prepared" --models "$we/assets/datasets"
python scripts/scene_builder.py "prepared" "scene-reviewed"
```

`mask_generator.py` 可选，用来预检或修正选区，输出 `id.png`。在配方里删掉原选区字段，改成 `"mask":"masks/sleeve.png"`，将 `expand` 和 `feather` 设为 0，避免对导出的蒙版重复处理。注意路径必须在配方目录内。

观察发丝是否误含脸部，手指是否缺失，活动层和补底是否留有轮廓。可在 `prepared` 修整同尺寸 PNG 或调整 `layers.json` 后直接构建。LaMa 按局部选区处理，细节复杂的大面积缺失容易模糊。分割需先给出位置，分离结果需视觉复核。可运行的分层配方见[《樱花心语》人物示例](../assets/scene-templates/sakura/recipe.json)。
