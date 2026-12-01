# Forest 01 自然宠物技术调研（2026-11-26）

> 后续用户确认了新版[角色制作图](../../art/forest01/wildbound-companion-production-sheet-v1.png)及[三阶段计划](three-stage-production-2026-11-26.md)。本文关于 Unity 优先的判断已被新计划替代，保留作为当时的技术研究记录。

## 结论

目标是接近真实、能从任意方向观看、能自然触摸互动的**一只**四足森灵。当前整图换姿势和 2D 切片 IK 均被实际画面否决；单图生成的 Pixal3D 网格也不具备可用于自然形变的拓扑。下一版应采用**完整可变形的 3D 角色 + 人工制作的核心动作 + 少量实时 IK 和次级运动**。引擎提供播放、混合和渲染能力，不能替代合格的角色模型与动作数据。

优先用 Blender 制作并验收引擎无关的角色资产；实时验证首选 Unity 6 URP。它支持 iOS、骨骼网格、表情 Blend Shapes、动画状态混合及 Animation Rigging 约束。Godot 仍可复用现有交互原型做同资产对照，但其高级四足 IK 需要更多自定义工作。Unreal 的 Control Rig、Full Body IK 和 ML Deformer 很强，移动端却不能直接套用桌面高成本毛发与渲染配置；首个 iOS demo 不应以这些高级功能为前提。这是根据官方能力文档与项目现状作出的工程判断，最终引擎还需同一角色资产在目标 iPhone 上比较。

## 为什么现有技术路线失败

| 路线 | 画面问题 | 结论 |
|---|---|---|
| 完整 2D 立绘换图 | 每张图的轮廓、纹理和肢体位置独立变化；60 fps 输出仍有姿势突变 | 可做概念动效，不满足自然动作和 360° |
| 生成图切片 + 2D IK | 关节处是图片拼接，不能产生真实皮肤、毛发和肌肉形变；四足接地不可信 | 停止继续微调；保留失败基线 |
| 单图转 3D + 自动绑骨 | 现有模型约 97 万面、无原生骨架，原始网格约 2.1 万个不连通块；自动权重实验出现撕裂、拉伸和错误姿态 | 仅用于造型参考，不作为最终拓扑与绑定底模 |

项目内的[资产审计与失败画面](../../art/forest01/README.md)记录了上述实测。Blender 官方说明，扫描或生成的混乱网格在需要绑定形变时通常必须重新拓扑；自动重网格未必形成适合关节形变的拓扑：[Retopology](https://docs.blender.org/manual/en/4.1/modeling/meshes/retopology.html)。

## 可用的先进技术及适用位置

1. **规范拓扑、四足骨架、手工蒙皮**：肩、肘、腕、髋、膝、踝、颈、下颌、尾根需要符合角色体态的关节和连续表面。这是基础，不是可由后处理绕过的步骤。眼睑、嘴角、舌头和关节修形用 Shape Keys / Blend Shapes；Blender 将其用于面部与骨骼修形，Unity 能导入并驱动这些表情。[Blender Shape Keys](https://docs.blender.org/manual/en/5.4/animation/shape_keys/introduction.html)、[Unity Blend Shapes](https://docs.unity.cn/Manual/BlendShapes.html)。
2. **人工制作的动作片段作为主运动**：先做待机、眨眼、注视、抚摸回应、舔毛、转身轻跳与落地。每段必须有清楚的重心、预备动作、脚掌接触帧、毛发和尾巴延迟。运行时用状态混合衔接；Unity 的动画过渡支持指定混合时长，Blend Tree 可同步脚掌接触相位。[Unity 动画过渡](https://docs.unity.com/en-us/engine/6000.6/manual/animation-section/animation-mecanim/animation-animator-controller/animation-state-machines/class-transition)、[Blend Trees](https://docs.unity.com/en-us/engine/6000.3/manual/animation-section/animation-mecanim/animation-animator-controller/animation-state-machines/animation-blend-trees/class-blend-tree)。
3. **IK 只修正局部接触**：落地时脚掌贴地、摸头时眼神和头部跟随、舔毛时口舌与前爪或胸毛对齐；不让 IK 从零“发明”整段跳跃。Unity Animation Rigging 提供 Two Bone IK 等约束；Unreal Full Body IK 也定位为地面对齐等程序性调整。[Unity Animation Rigging](https://docs.unity.cn/Packages/com.unity.animation.rigging%406.6/manual/ConstraintComponents.html)、[Unreal Full Body IK](https://dev.epicgames.com/documentation/unreal-engine/control-rig-full-body-ik-in-unreal-engine)。
4. **移动端毛发与光照**：优先连续主体表面、细致毛流贴图与少量关键轮廓毛卡；耳、尾、胸毛可加轻微骨骼次级运动。不要把桌面逐根毛发方案直接搬到手机：Epic 文档列明毛卡/毛发网格跨平台可用，而 Groom Strands 和蒙皮绑定有移动端限制。[Groom 平台支持](https://dev.epicgames.com/documentation/unreal-engine/groom-platform-support-in-unreal-engine)。Unity URP 的移动端路径和性能设置也需在真机调整。[URP 渲染路径](https://docs.unity.com/en-us/engine/6000.0/manual/render-pipelines/universal-render-pipeline/introduction/urp-concepts/rendering-paths/comparison)、[URP 性能设置](https://docs.unity.com/en-us/engine/6000.0/manual/analysis/graphics-performance-profiling/in-urp/optimize-for-better-performance)。
5. **暂不用于首个 demo 的高级系统**：Motion Matching 需要一库可搜索的高质量动作；现阶段仅一只宠物和少量互动，先把动作本身做好。ML Deformer 需要已绑定角色及外部生成的训练形变数据，不能修复缺失拓扑或无效骨架。[Unreal Motion Matching 样例](https://dev.epicgames.com/documentation/unreal-engine/game-animation-sample-project-in-unreal-engine)、[ML Deformer 工作流](https://dev.epicgames.com/documentation/unreal-engine/how-to-use-the-machine-learning-deformer-in-unreal-engine)。

## 引擎取舍

| 引擎 | 当前判断 |
|---|---|
| Unity 6 URP | 首选正式实时验证。iOS 支持、动画状态机、Blend Shapes、Animation Rigging 和移动端性能工具齐全。需要解决本机许可证激活并完成真机测试。[官方渲染管线支持表](https://docs.unity.com/en-us/engine/6000.5/manual/render-pipelines/choose-a-render-pipeline/feature-comparison)。 |
| Godot 4 | 现有交互工程可复用，能导入骨架和 Shape Keys，适合用同一资产快速比画面。`SkeletonModifier3D` 支持自定义 IK 与约束，但成熟四足控制需要更多工程实现。[SkeletonModifier3D](https://docs.godotengine.org/en/4.5/classes/class_skeletonmodifier3d.html)。 |
| Unreal 5 | Control Rig、Full Body IK、ML Deformer 能支持更复杂角色，但增加制作与移动端调优负担；不能把桌面 Nanite 和逐根毛发效果当作 iOS 前提。[移动端功能表](https://dev.epicgames.com/documentation/unreal-engine/rendering-features-reference?lang=en-US)、[Groom 平台支持](https://dev.epicgames.com/documentation/unreal-engine/groom-platform-support-in-unreal-engine)。 |

## 首个可评审 Demo 的制作顺序

1. 根据[用户确认的概念板](../../art/forest01/wildbound-companion-concept-board.png)固定三视图和四足关节比例，确认是“写实运动规律 + 风格化森灵外观”。
2. 做一只可旋转的灰模和连续拓扑，先检查正、侧、背 360° 体态、脚掌与关节；不先铺满毛发细节。
3. 完成骨架、权重、眼睑/眼球、张口/舌头，以及四段关键动作：自然待机、抚摸回应、舔毛接触、背向轻跳回正。逐帧审核脚掌接地、重心和表情。
4. 在同一竖屏森林场景接触摸与动画混合，用目标 iPhone 记录 10 分钟帧率、帧时间、内存、电量与录屏；Mac 上的 60 fps 导出视频不算真机流畅性证据。

**验收闸门**：灰模四方向成立、关节无破面或拉丝、四段动作原尺寸播放自然、舔毛实际接触、跳跃四足落地稳定、连续互动不留错误姿态、目标 iPhone 稳定运行。每一关未通过前不靠更多特效或程序插值掩盖。现有[角色制作包](../../art/forest01/CHARACTER_PRODUCTION_PACKAGE.md)的 3D 资产交付标准应据此恢复为当前主线。
