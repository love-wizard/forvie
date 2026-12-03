# 耳内白叶局部几何候选 v2（2026-12-03）

`build_parametric_leaf.py` 在当前 31 骨可编辑母资产上，沿固定三分之四机位向耳面投射三片有中脊的白叶曲面，复用原身体材质和 atlas。81 个新顶点从附近耳面传入 `ear_l_base`、`ear_l_tip`、`head` 权重，并接同一骨架；没有写入正式资源。可编辑结果为 [parametric-leaf-v1.blend](parametric-leaf-v1.blend)，重建报告为 [JSON](parametric-leaf-v1.json)。

固定相机检查：[正面](review-front.png)、[三分之四](review-threequarter.png)、[侧面](review-side.png)、[背面](review-back.png)、[耳根旋转 +17° / 耳尖反向 -11° 压力姿态](review-ear-pose-stress.png)。三分之四的叶片轮廓比 [v1 当前手机母资产](../ear-inner-topology-review-v1/mobile-baseline.png)清楚；侧面有可见的白色窄边，高模源侧面也有相近的边。背面没有大片穿透；压力姿态中叶片跟随耳朵，未见明显脱离。正面能清楚看到旧橙白碎纹残留，不能只凭三分之四效果通过。

另将现有 `WB_FS_v1.0_EarTouch` 动作作用到候选骨架，离线检查[第 1 帧](review-ear-touch-001.png)、[第 22 帧](review-ear-touch-022.png)和[第 43 帧](review-ear-touch-043.png)。[采样报告](review-ear-touch.json)显示 81 个叶片顶点在第 22 帧最大位移 67.386 mm，第 43 帧相对第 1 帧误差为 0；三帧自检未见明显叶片撕裂。`render_ear_touch_review.py` 可重建这些图和报告。这只证明 Blender 离线绑定，尚未证明 RealityKit 可见播放。

**暂不接入**：旧贴图的橙白碎纹仍从叶片间露出；三片共 96 面，使总数达到 15,054，超过 15,000 面预算 54 面；尚未验证 iPhone 可见播放。36 面试稿虽压到 14,994 面，却出现生硬折面与更明显的旧纹，也未通过。直接移植高模 2,270 面碎片再减到 181 面的试稿产生桃色破洞和眉旁黑缝，亦否决。

[桃色底面覆盖试稿](rejected-peach-underlay.png)可遮住一部分残影，但在原耳面上形成突兀的直边色块，同时把叶片间的自然层次压平，故否决。剩余问题要回到局部网格和贴图烘焙源处理。

下一版先清理旧白叶区域的网格/烘焙残影，同时保留桃色耳内与耳根原有白叶；随后做局部减面，用实际 `EarTouch` 比较中性/摆耳峰值/回正的正侧背与三分之四视角和手机转身录像。只有视觉、15k 面、绑定与 iPhone 动态检查均通过后，才能替换正式 USDZ。

重建命令：

```sh
/opt/homebrew/bin/blender -b art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v9-earfix-visible.blend \
  --python art/forest01/candidates/ear-inner-topology-review-v2/build_parametric_leaf.py -- \
  art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v9-earfix-visible.blend \
  art/forest01/candidates/ear-inner-topology-review-v2/parametric-leaf-v1.blend \
  art/forest01/candidates/ear-inner-topology-review-v2/review
```
