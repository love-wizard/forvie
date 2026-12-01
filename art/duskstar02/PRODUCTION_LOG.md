# 暮星貘制作记录

## 身份关

- 2026-11-30 用户认可[三分之四视角形象](references/duskstar-tapir-three-quarter-v1-candidate.png)及[四视图 v2](references/duskstar-tapir-turnaround-v2-candidate.png)。这些批准只覆盖角色设计，不覆盖 3D 输出。
- TRELLIS.2 参数沿用 Forest 01：seed 42、生成分辨率 1024、各阶段 12 步、300,000 面导出目标、2048 贴图。使用 `script/generate-tide-spirit-trellis2.py` 的相同服务调用，在运行时指定本角色的输入和输出路径；没有修改第一只宠物资产。

## v1 源模型：视觉否决

- [透明输入 v1](generation-inputs/duskstar-tapir-three-quarter-rgba-v1.png) SHA-256 `2d6ebc7eacd5c7381f1573a757aab0e1aa1d12f757382e6f2c8881ce3c26402f`。透明图仍有少量红黄边缘像素；高不透明 alpha 只有一个连通主体。
- [原始 GLB](candidates/trellis2-duskstar-tapir-v1.glb) 15,264,016 字节，GLB 文件头长度相符，SHA-256 `ec49d2876a84100a497435d91149d1df6aa94f13267458beefbd0731b17ecb37`。[结构审计](candidates/trellis2-duskstar-tapir-v1-audit.json)为 296,191 三角面，0 骨、0 形态键、0 动作。GLB 的 UV 拆点会夸大原始组件计数，不据此判定可绑定性。
- [正面](candidates/trellis2-duskstar-tapir-v1-front.png)、[左侧](candidates/trellis2-duskstar-tapir-v1-left.png)、[背面](candidates/trellis2-duskstar-tapir-v1-back.png)、[3/4](candidates/trellis2-duskstar-tapir-v1-three-quarter.png)：四足和短鼻轮廓大体存在，但眼睛变浅、额星几乎消失、背部金色星砂变为破碎污斑，周围有绿色碎片；背部还出现不规则裂口。**源模型视觉失败，不进入减面、绑定或应用。**
- 修正假设：提高输入中眼睛、额星和星砂大形状的边界清晰度，减少细碎斑纹，再生成一版高模。若同样失败，应先重新设计可生成的图案/源网格方法，而不是继续在坏高模上烘色。

## v2 高模：用户认可造型

- [透明输入 v2](generation-inputs/duskstar-tapir-three-quarter-rgba-v2.png) SHA-256 `45ba02bcecdd4882e8b8c2c149db1e2f3e8576c2b63760b5ddcb358bb3fb12c1`。保持已认可的貘体型、短鼻、四足和配色，放大眼部/额星，将细小星砂简化为大图案。它是 3D 生成输入，不替代获认可的角色图。
- [原始 v2 GLB](candidates/trellis2-duskstar-tapir-v2.glb) 10,322,632 字节，文件头长度相符，SHA-256 `e433b17484b810664444ddb5a3e9675642db34142a945ebfd184091f5e9caa00`。[结构审计](candidates/trellis2-duskstar-tapir-v2-audit.json)为 294,815 三角面、0 骨、0 形态键、0 动作；[贴图打包的 Blender 高模源](candidates/trellis2-duskstar-tapir-v2-source.blend)保留原始网格与两张参考图。用户在看到[正面](candidates/trellis2-duskstar-tapir-v2-front.png)、[左侧](candidates/trellis2-duskstar-tapir-v2-left.png)、[背面](candidates/trellis2-duskstar-tapir-v2-back.png)和[3/4](candidates/trellis2-duskstar-tapir-v2-three-quarter.png)后评价“这个版本真不错”。**保留它为高模造型基准，不将随后低模试验反向覆盖。**
- 相比 v1，眼睛、口鼻和体块明显改善，绿色浮片消失。仍需修整额星从一处变成两处、背斑形状不规则，以及侧背面局部面线。用户的造型认可不等于这些标记、动画和端上质量已通过。

## 移动端拓扑试验：两条自动路线均否决

- 使用 Forest 01 的 0.004 体素重建与 15k 减面，得到[连续灰模](candidates/trellis2-duskstar-tapir-v2-continuous-lod.blend)：15,000 三角面、单连通块、0 非流形边；但[正面](candidates/trellis2-duskstar-tapir-v2-continuous-lod-front.png)与[3/4](candidates/trellis2-duskstar-tapir-v2-continuous-lod-three-quarter.png)中眼睛/眼眶消失。**视觉否决，不烘色或绑定。**
- 保留原表面和材质直接减到[30k](candidates/trellis2-duskstar-tapir-v2-direct-lod-30k.blend)；[正面](candidates/trellis2-duskstar-tapir-v2-direct-lod-30k-front.png)、[侧面](candidates/trellis2-duskstar-tapir-v2-direct-lod-30k-left.png)与[3/4](candidates/trellis2-duskstar-tapir-v2-direct-lod-30k-three-quarter.png)虽然保住眼睛，却在脸、耳缘、肩、腿、尾和背面出现可见裂纹。**视觉否决，不导出手机包。**
- 下一步针对高模已获认可的脸与眼睛做局部重拓扑、连续眼周和贴图重投射；身体需要独立可变形面流。必须与高模同机位对照开眼、侧面、弯腿和尾根，再决定是否继续绑定。单纯降低三角面数或添加覆盖眼片都不能算完成。

## 2026-11-30 后续：焊缝低模与绑定验证

- 对高模原表面先以 0.000001 m 阈值焊接 UV 拆点，再减面和清除重复面，得到[15k 候选](candidates/trellis2-duskstar-tapir-v2-welded-lod-15k-clean.blend)及 [GLB](candidates/trellis2-duskstar-tapir-v2-welded-lod-15k-clean.glb)：14,997 三角面、7,123 顶点、1 套 UV 和原贴图。固定[正面](candidates/trellis2-duskstar-tapir-v2-welded-lod-15k-clean-front.png)、[侧面](candidates/trellis2-duskstar-tapir-v2-welded-lod-15k-clean-left.png)、[背面](candidates/trellis2-duskstar-tapir-v2-welded-lod-15k-clean-back.png)、[3/4](candidates/trellis2-duskstar-tapir-v2-welded-lod-15k-clean-three-quarter.png)保住了高模的眼睛、短鼻、四足和耳缘；相比直接减面，裂纹明显减少。此项只是**静态外观候选**，尚未获移动端视觉批准。
- 拓扑审计仍有 5 个连通块、438 条非流形边、108 条边界边。清除两个三角小浮片后，[绑定试验](candidates/trellis2-duskstar-tapir-v2-rig-probe-v1.blend)含 14,995 三角面、7,117 顶点和 26 骨；Bone Heat 给全部顶点赋权。初始耳动把脸带动约 23.94 mm，腿动把脸带动约 42.59 mm，**初始权重否决**。
- [脸部保护修正版](candidates/trellis2-duskstar-tapir-v2-rig-probe-v3-faceprotect.blend)将耳/腿误入脸部的权重转给头部，并将腿误入上胸的权重转给躯干。隔离姿态测得耳动和腿动时所圈定脸部区域位移均为 0 mm，耳区仍移动约 55.93 mm、腿区约 104.2 mm。腿部姿态仍牵扯胸口与星斑，不能视为可用行走动作。

## 动作工厂试验：结构通过，视觉否决

- [角色骨架配置](motion-profile-v1.json)与[动作配方 v2](motion-recipe-v2.json)复用第一只灵宠的 `script/compile-pet-motions.py`，编出真正骨骼驱动的 Idle、EarFlick、CuriousLook；[编译报告](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v2.json)为 `structural_pass_visual_review_required`。循环旋转误差和脚掌漂移为 0，耳动峰值脸部保护区位移为 0。结构通过**不等于动作可用**。
- 完整[Idle 视频](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v2-Idle.mp4)和[CuriousLook 视频](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v2-CuriousLook.mp4)揭示耳内侧/背面贴图在转头峰值露出方块状污斑；[第 48 帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v3-earfix-CuriousLook-frame-048.png)可见。限制头部只点头的[配方 v3](motion-recipe-v3.json)则在[第 24 帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v6-nod-CuriousLook-frame-024.png)露出头顶/耳背杂色。几种局部耳材质覆盖（v5、v6、v8、v9）又造成白块和硬边，全部否决。不要将这些试验 `.blend` 或视频用于模拟器。
- **当前关卡：**已认可的高模形象保留；15k 静态候选待移动端对照，绑定母版仍需修整非流形区域、胸腿权重与耳/头顶背面贴图。动作视觉关未通过，USDZ、模拟器和真机均未开始。下一步应对高模耳背与头顶做连续 UV/贴图重投射和局部面流修整，再从同一母版重新审查转头、点头、弯腿的全程，不靠限制动作幅度或材料块遮挡缺陷。
- 进一步尝试根据耳骨权重及耳形椭圆在 2048 图集上平滑重涂，而非另加材质。[v11 第 1 帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v11-earpaint-CuriousLook-frame-001.png)却在耳根和额星附近造成橙色越界，[第 48 帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v11-earpaint-CuriousLook-frame-048.png)的方块状阴影仍在，**否决**。这提示耳部重叠表面、法线或自阴影也需和 UV 一起检查；单改像素不足以修复。原始 v2 高模和 v4 绑定试验均未被覆盖。

## 耳部重叠几何定位

- 渲染帧的相机射线定位到右耳后层一组朝后面片。将其中 170 面从[绑定试验 v4](candidates/trellis2-duskstar-tapir-v2-rig-probe-v4-earfix.blend)的副本移除后，[CuriousLook 第 48 帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v12-rearremove-CuriousLook-frame-048.png)不再出现大块阴影，证明这层几何是主要来源；但[静止帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v12-rearremove-CuriousLook-frame-001.png)的耳心左缘留下三角缺口，**仍未通过视觉关**。
- 只移除 120 面的[窄修版](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v13-reartrim-CuriousLook-frame-048.png)保住耳缘，却留有小方块阴影。把 50 个剩余面反向并未解决。自动补洞产生 34/28 边的大多边形；翻面后[转头帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v16-fillflip-CuriousLook-frame-048.png)出现生硬的橙色平板和破口，**否决 v13–v16 作为成品**。
- 下一步必须重建右耳内外层的连续面流与 UV，再从正面、侧面、背面和动作全程检查；不能用大多边形补洞、贴图涂块或缩小动作代替。左耳与头顶背面仍需同样检查。所有这些试验均保存在 `candidates/`，没有覆盖认可的 v2 高模。

## 高模耳部重拓扑试验

- [v17 小边界补面](candidates/trellis2-duskstar-tapir-v2-rig-probe-v17-smallfill.blend)只保留 6、5、3 边三个补面；[前 3/4 视图](candidates/trellis2-duskstar-tapir-v2-rig-probe-v17-smallfill-three-quarter.png)及动作峰值改善，但[背视图](candidates/trellis2-duskstar-tapir-v2-rig-probe-v17-smallfill-back.png)露出耳背裂缝，视觉关仍失败。
- [v18 高模耳背贴片](candidates/trellis2-duskstar-tapir-v2-rig-probe-v18-earbackshell.blend)从认可的高模取 4,247 面，使[静态背视图](candidates/trellis2-duskstar-tapir-v2-rig-probe-v18-earbackshell-back.png)较完整；但[转头第 48 帧](candidates/trellis2-duskstar-tapir-v2-motion-pilot-v18-earbackshell-CuriousLook-frame-048.png)再次出现耳内阴影，叠加贴片亦不能交付。
- 核对实际权重后发现画面右侧耳朵使用的是角色自身的 `ear_l_base/tip`，而不是 `ear_r`。第一次体素耳灰模试验误用了后者，造成重叠。更正后，[v20 灰模](candidates/trellis2-duskstar-tapir-v2-rig-probe-v20-earretopo-gray.blend)从高模耳区截取、体素重建并减面，移除了低模 537 个耳面；[3/4](candidates/trellis2-duskstar-tapir-v2-rig-probe-v20-earretopo-gray-three-quarter.png)与[背面](candidates/trellis2-duskstar-tapir-v2-rig-probe-v20-earretopo-gray-back.png)显示耳形存在，但截取范围侵入额头，根部形成黑色开边，材质和 UV 尚未重建。**灰模视觉失败，未作为母版。**下一次应收紧耳根切线，保留额头表面，并在闭合面流上重新投射高模耳心与紫色耳背颜色。

## 原始高模直接绑定的诊断

- [v22 高模绑定试验](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v22.blend)将低模 25 个顶点组的权重用最近顶点传至 190,428 个高模顶点，所有顶点均获权重，最多 13 个影响；静止[第 1 帧](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v22-CuriousLook-frame-001.png)保住了获认可的脸与体块。但是[转头第 24 帧](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v22-CuriousLook-frame-024.png)与[第 48 帧](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v22-CuriousLook-frame-048.png)在耳根、额毛、眼周出现明显撕裂；仅用高模面数和自动权重转移不能达到第一只灵宠的动作质感。**高模绑定试验否决，不做手机导出。**后续需重建耳根/眉眼的连续可变形面流，并在隔离姿态下逐区重刷权重。
- [v23](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v23-weightrepair.blend)按部位重分 35,314 个头部顶点、7,611 个画面右耳顶点和 4,777 个画面左耳顶点；[峰值](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v23-weightrepair-CuriousLook-frame-024.png)的额毛好于 v22，但耳根/脸颊仍撕裂。扩大脸部保护的 [v24](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v24-facewide.blend)反而使[耳缘破面](candidates/trellis2-duskstar-tapir-v2-high-rig-probe-v24-facewide-CuriousLook-frame-024.png)更明显。两个权重试验均否决；局部权重掩码不能替代连续面流。

## 同输入换种子的源模型对照：否决

- 使用 v2 已认可的透明输入，保持 TRELLIS.2 的 1024 分辨率、12 步各阶段、300k 导出目标与 2048 贴图，只把 seed 从 42 改为 43，得到[原始 GLB](candidates/trellis2-duskstar-tapir-v3-seed43.glb)和[生成元数据](candidates/trellis2-duskstar-tapir-v3-seed43.json)。文件长度校验通过，10,467,404 字节。
- 固定[正面](candidates/trellis2-duskstar-tapir-v3-seed43-front.png)、[侧面](candidates/trellis2-duskstar-tapir-v3-seed43-left.png)、[背面](candidates/trellis2-duskstar-tapir-v3-seed43-back.png)和[3/4](candidates/trellis2-duskstar-tapir-v3-seed43-three-quarter.png)显示耳背较完整，但脸型变窄，额毛和眼神改变，背部橙色斑纹扩大且形状不同于获认可 v2。**源模型视觉关否决**，不进入减面或绑定；继续以 v2 高模为身份基准。

## 更细的连续体素路线：否决

- 从认可 v2 高模以 0.002 m 体素重建，再减至 30,000 三角面，得到[灰模](candidates/trellis2-duskstar-tapir-v2-finevoxel-30k-v25.blend)。它比 0.004 m 试验细一倍，非流形边为 0，但约 2,837,116 面的体素结果减面后仍将眼珠/虹膜并入眼眶；[正面](candidates/trellis2-duskstar-tapir-v2-finevoxel-30k-v25-front.png)与[3/4](candidates/trellis2-duskstar-tapir-v2-finevoxel-30k-v25-three-quarter.png)明显失去认可的眼神。**静态视觉关否决，不靠覆盖眼片补救。**GLB 导出也报告网格无效，且有一个极小孤立组件；不能当移动资产。

## 同种子原生 100k 网格路线：静态进步，动作仍需修

- TRELLIS.2 的 `decimation_target` 最小值是 100,000，不能直接生成 30k。沿用已认可 v2 的输入、seed 42 和其他生成参数，得到[原生 100k GLB](candidates/trellis2-duskstar-tapir-v27-native-100k.glb)。固定[正面](candidates/trellis2-duskstar-tapir-v27-native-100k-front.png)、[左侧](candidates/trellis2-duskstar-tapir-v27-native-100k-left.png)、[背面](candidates/trellis2-duskstar-tapir-v27-native-100k-back.png)、[3/4](candidates/trellis2-duskstar-tapir-v27-native-100k-three-quarter.png)接近认可 v2 的眼神、轮廓和配色；这是新候选，未获用户单独批准。
- 将原生 99,986 面网格的 UV 拆点以 0.000001 m 阈值焊接，再减至[30k 母网格候选](candidates/trellis2-duskstar-tapir-v27-native-lod30-v29.blend)：30,000 面、14,924 顶点、4 个连通块、127 条非流形边、45 条边界边。相较早期 15k 的 438/108，拓扑有所改善；[正面](candidates/trellis2-duskstar-tapir-v27-native-lod30-v29-front.png)与[3/4](candidates/trellis2-duskstar-tapir-v27-native-lod30-v29-three-quarter.png)也保住眼睛与体块。此结果仅为**静态候选**，非流形区域仍需定位。
- 移除两个 6/5 顶点孤岛后，[v31 初始绑定](candidates/trellis2-duskstar-tapir-v27-native-rig-v31.blend)为 29,987 面、14,913 顶点、26 骨，全部顶点有权重。隔离弯曲测试发现耳动带动脸部 24.29 mm、前腿弯曲带动脸部 42.34 mm，故自动权重失败。
- [v34 脸部渐变权重](candidates/trellis2-duskstar-tapir-v27-native-rig-v34-faceblend.blend)将上述误动降到 0.33/0.53 mm；[v35 胸部保护](candidates/trellis2-duskstar-tapir-v27-native-rig-v35-chestguard.blend)将前腿动作带动脸部降到 0.09 mm，胸前毛束的弯曲也改善。[前腿单独弯曲 3/4](candidates/trellis2-duskstar-tapir-v27-native-rig-v35-chestguard-leg-only-three-quarter.png)与[侧面](candidates/trellis2-duskstar-tapir-v27-native-rig-v35-chestguard-leg-only-left.png)是当前诊断证据；并非完整行走验收。
- 在 v35 上编译[真实骨骼动作试验](candidates/trellis2-duskstar-tapir-v27-native-motion-v36.blend)：Idle、EarFlick、CuriousLook 结构门禁通过，循环旋转误差与脚掌漂移均为 0。固定峰值帧显示 [Idle 31](candidates/trellis2-duskstar-tapir-v27-native-motion-v36-Idle-031-three-quarter.png)姿态较稳，但[探头 24 帧](candidates/trellis2-duskstar-tapir-v27-native-motion-v36-CuriousLook-024-three-quarter.png)左耳外缘有小裂口，[探头 48 帧侧面](candidates/trellis2-duskstar-tapir-v27-native-motion-v36-CuriousLook-048-left.png)也能看到耳部折痕。**动作视觉关未过；不得导出 USDZ 或用静态模型伪装模拟器动效。**下一步先局部定位左耳裂口的面片、UV 与骨权重，修完后复查完整动作，再考虑手机包。

## 暂停点：v40 动态候选与独立模拟器

- 2026-11-30 用户要求先保存进度、暂停。上一节的结论对应 v36；此后分析发现耳上部相邻顶点的权重差异很大（例如顶点 19 的 head 权重 0.928，而邻近顶点 33 的 ear_r_tip 权重 0.567）。直接将 672 个耳部顶点硬分配给耳骨的 v37/v38 加重裂口，已否决。对 803 个耳上部顶点做 12 轮邻域权重平滑的[v39 绑定候选](candidates/trellis2-duskstar-tapir-v27-native-rig-v39-earsmooth.blend)改善了裂口；从同一母版编译的[v40 动作候选](candidates/trellis2-duskstar-tapir-v27-native-motion-v40.blend)再次结构通过。[探头 24 帧 3/4](candidates/trellis2-duskstar-tapir-v27-native-motion-v40-CuriousLook-024-three-quarter.png)和[背面](candidates/trellis2-duskstar-tapir-v27-native-motion-v40-CuriousLook-024-back.png)没有先前的大裂口，但耳尖附近仍有小暗点，**动作视觉关尚未正式通过**。
- 从 v40 导出[主模型 Idle USDZ 试稿](candidates/duskstar-v41-idle-review.usdz)、[摆耳动作包](candidates/duskstar-v41-earflick-review.usdz)与[探头动作包](candidates/duskstar-v41-curiouslook-review.usdz)，三者 `usdchecker --arkit` 均通过。首次导出的 `duskstar-v40-idle-review.usdz` 错误地将两张贴图写到同名 `duskstar-atlas.png`，**不得使用**；v41 保留独立的 `Image_0.png`、`Image_1.png` 路径。USDZ 仍是 RealityKit 导入试稿，不是发布资产。
- iOS Debug 中新增独立的“暮星貘”预览入口、[预览视图](../../apps/ios/WildboundApp/DuskstarPreviewView.swift)和对应 UI 测试；第一只灵宠仍在原页面。`xcodegen generate` 和 Debug `xcodebuild build` 通过。专用 `Duskstar Preview iPhone` 模拟器 UDID `E726A2F3-0F5D-453B-8E52-018CA04199B2` 已创建并安装应用。手动观察到暮星貘以正确颜色、正面朝向加载，页面状态为 `Animated`；**摆耳/探头的 RealityKit 播放和截图尚未可靠验证**。共享 Simulator 桌面窗口同时被其他任务切换，定向 UI 测试一度因并行设备争用/启动问题失败或卡住，不得据此宣称动作端上通过。
- **恢复顺序：**先检查独立模拟器上的定向 UI 测试及 RealityKit 动作播放，再保存可复查的手机截图；若动作包骨骼绑定不一致，修导出或预览控制器。随后回到耳尖暗点、完整动作视觉关，并补第一只灵宠同等级的触摸、抬放、尾部、休息等动作和真机验证。不要将 v40 或 v41 当作已交付灵宠。
