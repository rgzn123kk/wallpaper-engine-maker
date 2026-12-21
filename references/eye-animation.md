# 眨眼

优先使用画师给出的同姿态眼帧。睁眼已画在脸上时，半闭和闭眼应覆盖原眼白、瞳孔、睫毛与高光。脸部底图无眼睛时，添加 `open` 层。状态共用同一个计时器，避免左右眼不同步。

```json
[
  {"id":"face","file":"face.png","parent":"body"},
  {"id":"eye_open","file":"open.png","parent":"face","motion":"open"},
  {"id":"eye_mid","file":"mid.png","parent":"face","motion":"half"},
  {"id":"eye_shut","file":"shut.png","parent":"face","motion":"closed"}
]
```

只有原图时，在顶层给 `eyes` 数组。每眼用 `{"box":[324,206,386,247],"ink":"#39253e","thickness":2.5,"tilt":-0.06}`。框内上下留一圈干净肤色，避开眉毛、镜框、刘海。`tilt` 按框高比例调整内外眼角高差。用 LaMa 生成净肤，再画可编辑眼线与半闭贴片。平涂插画可写 `"skin":"#ffd6af"` 提供参考肤色。脚本沿上下边缘取样渐变，超出色差阈值时用参考色，无需模型。小框、侧脸、厚涂和镜片反光优先单独画贴片。手工眼层和 `eyes` 二选一。

自动眼皮会放在最前面，默认跟随 `background`。脸也在运动时设置顶层 `eye_parent`。有前景遮挡时，在 `prepared/layers.json` 中把眼皮排到脸上方、刘海与眼镜下方，并清掉遮挡区。合成检查眨眼瞬间皮肤色差和描线粗细。

默认 `natural` 约每 2.6–5 秒眨眼，落下 58 ms、闭合 72 ms、抬起 80 ms，偶尔连眨。只有闭眼帧时缩短切换。低帧率下闭合太短会漏帧，可在预设延长 `shut`。关闭 `eyeblink` 应回到睁眼。Puppet 可改用 [Blend Shapes](https://docs.wallpaperengine.io/en/scene/puppet-warp/blendshapes.html) 或 [Texture Channels](https://docs.wallpaperengine.io/en/scene/puppet-warp/texturechannels.html)。
