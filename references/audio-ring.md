# 原生 Scene 音频光环

先看原图的留白、明暗和人物动作范围。为频谱向外伸展和下方两行媒体信息留出空间，避开脸、手、桌面图标。颜色从插画取样。希望沿用 Web 模板的圆环时见 [Web 配方](recipes.md)。

## 新建和追加

从技能根目录执行，输出选新目录。图片、配方、已准备的分层目录都支持 `--ring`。

```powershell
python scripts/scene_builder.py "picture.jpg" "out/circle" --ring circle
python scripts/scene_builder.py assets/scene-templates/sakura/recipe.json "out/heart" --ring heart
python scripts/scene_ring.py "out/plain" "out/music" --ring "ring.json"
python scripts/scene_validator.py "out/music"
```

- `heart` 使用[粉色心形预设](../assets/animation-presets/heart.json)，开启时间、日期、媒体和同色涟漪。`circle` 默认仅显示圆形频谱。两者均可在壁纸属性中分别切换光环、时钟、媒体和涟漪，调整灵敏度。关闭光环仍能单独使用其他组件。
- 追加时将 `out/plain` 换成本工具生成且能通过校验的未加环工程。工具复制项目后再写入，保留原目录。已有 `ring_` 图层或同名前缀属性时从基础工程重新生成。原始工坊包、编辑器重压缩过的工程和定制完整版不适用。

## 自定义

下面是可独立保存为 `ring.json` 的配置。也可把整个对象放到人物配方的顶层 `audio_ring` 字段中，或写 `"audio_ring": "heart"` 直接使用预设。命令行配置优先，完整替换配方中的光环配置。

```json
{
  "shape": "heart",
  "center": [0.835, 0.40],
  "radius": 0.17,
  "bands": 32,
  "color": "#DF6F97",
  "ink": "#85415F",
  "sensitivity": 100,
  "clock": true,
  "media": true,
  "ripples": true
}
```

- `shape` 可选 `circle`（默认）或 `heart`。自定义对象中 `clock`、`media`、`ripples` 缺省为关闭。要保留整套心形效果可复制预设再调整。
- `center` 从左上角起算，分别按画宽和画高取 0 到 1。省略时自动靠右，窄画面会向内收。`radius` 是短边的比例，范围 0.045 到 0.36，默认 0.17。中心左右和上方各留至少 1.34 倍半径，下方留 2.05 倍，便于随时打开媒体显示。
- `bands` 每声道可取 16、32 或 64（默认）。两侧独立响应，快升慢降。总计新增 2 × 频段数 + 10 个图层，低配置先试 16。频谱条共用一张贴图。`sensitivity` 范围 0 到 300，默认 100，设为 0 时保留轮廓。
- `color` 为光环与涟漪共用色，`ink` 为文字色，格式均为 `#RRGGBB`。媒体底色随文字明暗调整。位置、颜色、形状和频段数在构建时确定。

## 验收

按[引擎预览](scene-creation.md#引擎实测与导入)检查。静音时频谱条收起，播放音乐后检查两侧响应。确认时钟和日期清晰、长标题截断、暂停和停止显示正确。曲名、歌手和进度取决于系统媒体会话与播放器提供的数据，无标题时隐藏媒体区。连续点击应出现最多四组重叠涟漪，长按只触发一次。检查各开关恢复后人物动作仍正常。
