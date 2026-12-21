# SceneScript 的属性绑定

- 本地声明在 `wallpaper_engine/ui/dist/monaco/autocomplete/lib.sceneScript.d.ts`，配合 [事件和对象参考](https://docs.wallpaperengine.io/en/scene/scenescript/reference.html)。绑定入口为图层属性齿轮菜单的 Bind Script。用 `'use strict'`，属性脚本返回类型与该属性一致。
- `assets/scenescript-templates/motion.js` 由构建器填入轨道、初始属性和眨眼间隔后，嵌入背景的 `visible.script`。所需图层按唯一名字查找。编辑时同步更新名字和控制器配置，避免与原有属性绑定互相覆盖。隐藏眼层由始终活动的背景驱动。
- `init` 保存初始位置、转角和缩放，`update` 使用以秒为单位的 `engine.frametime`，单步上限 0.1 秒。旋转围绕全画布枢轴执行。输入左上原点，场景中的 y 为画布高度减输入 y。`thisLayer.angles` 使用度，`getLocalBoneAngles` 和 `setLocalBoneAngles` 使用弧度。骨骼覆盖需要逐帧应用。
- `applyUserProperties(changed)` 只给变化项，先用 `changed.hasOwnProperty('hairpower')`，数值直接读 `changed.hairpower`，保留零与 false。工程里的原生直接绑定可用 `{"user":"hairpower","value":100}`。Web 的 `properties.key.value` 逻辑单独见 [Web 指南](web-creation.md)。
- 风场由 `assets/scene-templates/wind/` 中的效果描述、材质和着色器组成。脚本不逐像素操作。用 `g_Time` 求相位，权重与时间延迟由局部蒙版给出。画面全黑时先确认 WE 的 `log.txt` 是否新增着色器报错，再分别关闭效果和图层脚本定位原因。
