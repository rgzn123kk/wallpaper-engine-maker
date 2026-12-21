# 呼吸和肩肘腕联动

独立图层按全画布像素标注关节。父级负责把下级枢轴带到新的位置，子级在此基础上旋转。父子关系与前后遮挡分开处理。下面是可放入 `layers` 的片段。

```json
[
  {"id":"body","file":"torso.png","motion":"breath","lift":3,"period":4.7,"bleed":14},
  {"id":"upper","file":"upper.png","motion":"limb","parent":"body","pivot":[640,490],"degrees":2,"period":5.6},
  {"id":"forearm","file":"forearm.png","motion":"limb","parent":"upper","pivot":[512,585],"degrees":3.5,"period":5.6,"phase":-0.08},
  {"id":"hand","file":"hand.png","motion":"limb","parent":"forearm","pivot":[457,423],"degrees":2.2,"period":5.6,"phase":-0.13}
]
```

- `lift` 是垂直位移峰值，单位像素。面部、发根、衣领要随上身呼吸。脚底或坐骨固定时只移动上半身。腿部链改成髋、膝、踝三个轴心。拿东西时把物件跟在手掌下。
- 用 `degrees` 控制相对角度，正负号决定方向。父子转角会叠加。做小动作时从近端到远端略微延迟，`phase` 用周期数。将肘腕附近的色块画成重叠的圆弧，先拆出完整的手臂再画肘接缝。
- 工程生成后检查最远点和反转点，调到两倍强度确认袖口不会断裂。保持持物点、双脚或坐姿固定需要 IK 时，转到 [Puppet 绑定](character-rigging.md) 和 [官方 IK 文档](https://docs.wallpaperengine.io/en/scene/puppet-warp/inversekinematics.html)。
