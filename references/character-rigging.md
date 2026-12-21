# Puppet Warp 骨骼与权重辅助

分层关节动画直接用 [父子联动](body-animation.md)。连续网格弯曲、关节约束、IK、表情混合或已有 Puppet 走这里。静态 PNG 没有骨骼索引，调用骨骼函数前需在编辑器创建并保存 Puppet。

## 生成关节图和权重参考

针对单个独立部件建立 `rig.json`。坐标基于该 PNG 的左上角，蒙版可省略，默认用源图透明度。父骨排在子骨之前。轴心以骨头的 `head` 为准，`tip` 指向下一关节。名称采用小写 ASCII 标识，和编辑器里对应骨名一致。

```json
{
  "source":"arm.png",
  "bones":[
    {"name":"upper","head":[140,60],"tip":[120,240],"radius":44,"degrees":2,"period":5},
    {"name":"lower","parent":"upper","head":[120,240],"tip":[60,375],"radius":35,"degrees":4,"phase":-0.09,"period":5}
  ]
}
```

```powershell
python scripts/rig_assist.py "rig.json" "rig-guides"
```

输出 `joints.png`、`joints.json`、每根骨的 `weight-名称.png` 和 `bones.js`。脚本按像素到骨段的距离分配高斯权重，`radius` 越大影响越宽，每个像素的权重和等于输入蒙版值。这些灰度图用于绘制参考。若两条肢体靠得很近，分开处理，避免跨肢体串色。

## 编辑器步骤

1. 在 [Puppet Warp](https://docs.wallpaperengine.io/en/scene/puppet-warp/introduction.html) 中从角色图层创建 Puppet。先剔除无关透明区。多部件可用 [Character Sheet](https://docs.wallpaperengine.io/en/scene/puppet-warp/charactersheet.html)。保持初始轮廓，在肘膝、发梢、嘴角周围增加网格细分。
2. 对照 `joints.png` 依次建立根骨与子骨，校准方向和父级。锁好发根、躯干和接缝固定区。参考权重图绘制并平滑关节，确认末端不会拉动躯干，关节内侧没有折叠。生成器不写入编辑器的 Puppet 二进制网格或顶点权重。
3. 需要周期摆动时，将生成的 `bones.js` 绑定到此 Puppet 图层未使用的可见性属性。保留已有脚本，冲突时手工合并 `init` 和 `update`。脚本按名字查骨，围绕初始局部转角摆动，未匹配骨会跳过。物理、IK 或现有关键帧控制的轴不要同时覆盖。`degrees:0` 会固定该轴，想保留原动画就从驱动表去掉它。
4. 下肢固定参考 [骨骼约束](https://docs.wallpaperengine.io/en/scene/puppet-warp/boneconstraints.html)，呼吸、表情和手部动作参考 [多动画混合](https://docs.wallpaperengine.io/en/scene/puppet-warp/animationmixing.html)。分别验证每条链，再叠加。引擎预览通过并保存重开后，才将实际 Puppet 绑定列为完成。
