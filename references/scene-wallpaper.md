# Scene 壁纸（WE 场景编辑器）与创意工坊包结构

Web 壁纸之外，Wallpaper Engine 还有 scene / video 两类。本文件说明 scene 壁纸由什么组成、能不能用代码直接生成、以及逆向学习现成作品的方法。配合 `scripts/we_tool.py` 使用。

## 1. 先判断可行性

| 类型 | 主文件 | 能否纯代码产出 | 说明 |
|---|---|---|---|
| `web` | `index.html` | **能，完全可** | HTML/CSS/JS + Canvas/WebGL。自定义属性、音频可视化、媒体信息(SMTC)、鼠标交互、时钟都支持。详见 `ai-reference.md` |
| `video` | `xxx.mp4` / `.webm` | 能（需转码） | 静态循环视频，没有自定义属性与交互 |
| `scene` | `scene.json` | 支持生成二维图层场景 | [原生制作](scene-creation.md) 生成贴图、材质、模型、局部效果和 SceneScript，Puppet 需要编辑器绑定 |

## 2. scene 项目文件夹（编辑器里的形态）

`steamapps/common/wallpaper_engine/projects/defaultprojects/neon_sunset/` 这类本地工程：

```
project.json          # 元数据 + general.properties（用户可调属性）
scene.json            # 相机 / 全局 / objects 节点树
materials/            # 材质 *.json + 贴图 *.tex
models/               # 图层/模型 *.json
effects/              # 效果（编辑器内置效果直接以 effects/<name>/effect.json 引用）
particles/            # 粒子预设
shaders/              # 自定义 GLSL 源文件
scripts/              # SceneScript 等脚本资源
preview.jpg
```

创意工坊里下载后的条目只有 `project.json` + `scene.pkg` + 预览图 + `shaders/blobsSM40/*.dxs`：
- `scene.pkg` = 把上面 `scene.json / materials / models / effects / particles / shaders` 打成一个包；
- `blobsSM40/*.dxs` 是运行时生成的着色器编译缓存，不进包、无需理会（改动时间可能比订阅时间新）。

## 3. scene.pkg 容器格式（PKGV0001 / PKGV0018，小端）

```
uint32 siglen (=8) | "PKGV0001" | uint32 entry_count
entry_count × { uint32 name_len, char name[name_len] (utf-8), uint32 offset, uint32 size }
file data ...                # offset 相对于 entry 表结束处
```

`sig` 有 `PKGV0001`、`PKGV0018` 等多个版本号，条目表布局一致；`we_tool.py` 两者都能读。

```bash
python scripts/we_tool.py list   <path>/scene.pkg
python scripts/we_tool.py unpack <path>/scene.pkg  <outdir>
```

解包内容可能缺工程元数据、编辑器源文件或外部资源。补齐合法的工程依赖后再验证。

## 4. scene.json 解剖

顶层：`camera`（eye/center/up）、`general`（ambientcolor、clearcolor、orthogonalprojection、farz/nearz、zoom、hdr、orthogonal…）、`objects`（数组）、可选 `version`。

`objects[]` 常见字段：`id`、`name`、`image`（指向 `models/xxx.json` 的图层模型）、`model`、`particle`（`particles/xxx.json`）、`origin / scale / angles`、`visible`、`alpha`、`color`、`effects[]`、`locktransforms`。单张图、裁切分块图层、纯色占位层（`models/util/solidlayer.json`）都是同一套对象。

`effects[]` 每一项是一次效果实例：

```json
{
  "file": "effects/pulse/effect.json",
  "id": 9,
  "name": "呼吸(待优化)",
  "passes": [{
    "combos": { "DIRECTION": 1 },
    "constantshadervalues": {
      "speed": { "user": "breathe_velocity", "value": 1.3 },
      "strength": {
        "script": "'use strict';\nlet strength = 0.1;\nexport function update(value){ return strength }\nexport function applyUserProperties(p){ if(p.hasOwnProperty('breath')) strength = p.breath }",
        "value": 0.1
      }
    }
  }]
}
```

- `"user": "<property_key>"` 把该参数直接绑定到 `project.json` 的属性；
- `script` 是 SceneScript（ES module 风格）：`export function update(value)` 每帧改参数、`applyUserProperties(changed)` 响应设置变化。颜色在此处是 Vec3，而不是 web 的字符串。
- 可用的编辑器内置效果名常见于解包结果：`waterwaves`、`waterripple`、`shake`、`pulse`、`opacity`、`transform`、`spin`、`twirl`、`tint`、`chromaticaberration`、`blurprecise`、`perspective`、`blendgradient`，以及社区效果（`effects/workshop/<id>/<name>/effect.json`）。

## 5. 案例：`2932157836`（星浴 Hoshi-yoku）

`python scripts/we_tool.py inspect <dir>` 输出摘要：

- 140 个 pkg 条目：materials×76、shaders×38、effects×16、models×8、particles×1、scene.json×1；`scene.json` 102 KB；文件系统 105 个文件 27.4 MB。
- 22 个对象，是**分层立绘**：`眼睛v2`、`基础层v2`、`右侧腿`、`领带`、`头发v2`、`左侧手臂`、`[front]/[back] 音频可视化`（solidlayer 占位层）、`[粒子]涡流星星`、`涟漪`、`时钟1`、`时钟2`、`Media Background 1` 等。
- 效果实例：`waterwaves×15, pulse×11, opacity×10, waterripple×7, shake×6, Simple_Audio_Bars×4, transform×4, chromaticaberration×4, shine×4, spin×2, twirl×2, tint×2`。
- 123 个属性：`breathe`、`wink`（+百分比/上眼皮范围/速度）、`arm_swing`、`palm_swing`、`legs_swing`、`tie_fluttering`、`hair_fluttering`、`hair_floating`、`stars_floating`、`water_ripple`、`star_particles`、新/旧音频可视化、媒体组件、时钟、`[Old]` 兼容项；另有 `sds`（`Show detailed settings`）总开关，用 `condition: "sds.value && ..."` 隐藏全部细项。

这些效果用分层、参数和脚本协作。只有单图时，先制备遮挡区、眼皮和活动部件，再分层驱动。

## 6. 在编辑器内手工制作的流程

1. Wallpaper Engine → 壁纸编辑器 → 新建壁纸 → 选 Scene 模板（或选一张图创建）。
2. 把分层 PNG（或 PSD 导入）放成独立图层，摆好 origin/scale/层级。
3. 在右侧「效果」里给每层加效果（如水波、摆动、发光、模糊、色散），按需调参数。
4. 在「项目设置 → 属性」里加开关/滑块/颜色/下拉，再到属性脚本（SceneScript）或效果参数的 `user` 绑定里接线。
5. 预览调好 → 发布到创意工坊（只能在应用内发布；不要用任何脚本或外部工具上传，会封号）。

编辑器文档：<https://docs.wallpaperengine.io/en/scene/overview.html>（SceneScript / 属性 / 效果 / 粒子各有子页）。

## 7. 注意

- 解包别人的创意工坊作品仅供学习；直接把别人的贴图/模型/场景放回自己作品里发布需要原作者授权。取用他人插画时在 description 标注画师与来源（星浴的原作：にもし / pixiv 104001022）。
- 不要用代码生成/伪造 scene.pkg 来发布；scene 类型只通过 WE 编辑器保存发布。
