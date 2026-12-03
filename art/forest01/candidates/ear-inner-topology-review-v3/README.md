# 耳内旧碎纹可见面定位与 UV 修补试验（否决）

在 v2 的三片蒙皮白叶上，`audit_ear_faces.py` 将正面相机附近 518 个原身体面记录为面号、屏幕位置、原 UV 与贴图采样；`sample_visible_ear.py` 对 1149 个实际可见采样点做射线反查，区分新叶片与原身体网格。这样可以定位叶片间露出的旧碎纹，而不靠整个贴图的颜色阈值猜测。

`probe_repaint_old_leaves.py` 从这些采样中选出 40 个原身体面，临时把其 UV 指到现有桃色采样点，并输出[正面](repaint-probe-front.png)、[三分之四](repaint-probe-threequarter.png)、[侧面](repaint-probe-side.png)。白纹有所减少，但正面耳内出现硬三角色块与叶缘棕色碎边；侧面仍能看见耳外的白色薄片。**视觉不通过，不导出、不接入正式 USDZ。** 这也说明单按正面像素选面改 UV，无法修复旧网格的重叠轮廓与烘焙层次。

补查身体网格的顶点连通性：14,958 个原面属于同一个连通分量，旧白纹不是可直接整块删除的独立网格岛；应以明确边界做局部重拓扑，不能靠删除整岛节省面数。

可复现输入是 v2 的 `parametric-leaf-v1.blend` 和 `review-front.png`，数据在 `ear-faces.json`、`visible-ear.json`、`repaint-probe.json`。定向测试在临时目录重跑三个脚本，并确认源文件 SHA-256 不变。后续应在原耳局部重新整理旧叶几何与 atlas，给新叶留出干净桃色衬底，同时在正侧背、三分之四和耳部动作峰值检查；本次试稿不能作为生产修复。
