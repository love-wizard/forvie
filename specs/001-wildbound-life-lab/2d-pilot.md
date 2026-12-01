# Forest 01：首个 2D 宠物样片

## 决策

首个样片可以先用 2D 做角色表现。**主视觉参考是用户确认的 [Wildbound 森林伙伴设定板](../../art/forest01/wildbound-companion-concept-board.png)**，角色应保留苔绿毛色、叶脉耳、枝角、肩背叶饰、金色护符与成熟山野守护灵气质。此前按 `concept-v2.png` 生成的棕色狐狸是偏离主设定的试验，不再作为 2D 角色基准。目标是让一只成年四足森灵在竖屏森林里有清晰的眼神、眨眼、点头、摇头、舔毛和轻跳反馈。2D 不能提供真正连续的 360° 自由旋转；如需展示背面或侧面，必须另画对应方向与过渡帧。现有 3D 工程保留为技术对照，不用旧的 Pixal3D 网格继续制作角色美术。

## 技术做法

- 延用 Godot 4 与现有森林背景、触摸状态机。已否决的分层切片实验采用：独立绘制头颈、躯干、尾巴与四条腿，腿分上下段用 IK 连续屈伸，眼睛和口舌在局部区域切换。部件接缝需继续修整，避免可见的硬纸片感。早期完整关键姿态方案保留作技术对照。
- 第一版固定正面偏三分之四视角。拖动时只做小角度注视或明确切到另画的侧/背方向；不把 2D 图片旋转冒充 360°。
- 先在 390×844 竖屏截图和短片中验收角色与森林的光色、脚掌接地、表情辨识度和动作连贯，再接完整交互。

## 已生成的视觉验证

当前主角色的透明 RGBA **静态关键姿态**：

- [站立基准](../../apps/godot/WildboundLifeLab/assets/forest-spirit-v1.png)
- [闭眼](../../art/forest01/forest-spirit-2d-blink-v1.png)与[待机眨眼评审短片](../../art/forest01/forest-spirit-2d-blink-review.mp4)
- [站立到坐下的屈腿过渡](../../art/forest01/forest-spirit-2d-lower-v1.png)
- [屈腿坐下](../../art/forest01/forest-spirit-2d-groom-crouch-v1.png)
- [前爪抬至胸前](../../art/forest01/forest-spirit-2d-groom-paw-half-v1.png)
- [抬爪、舌头收回](../../art/forest01/forest-spirit-2d-groom-pause-v1.png)
- [舌头接触前爪](../../art/forest01/forest-spirit-2d-groom-v1.png)
- [Godot 森林场景截图](../../art/forest01/forest-spirit-2d-scene-review.png)、[舔毛动作评审短片](../../art/forest01/forest-spirit-2d-groom-review.mp4)
- [点头与摇头评审短片](../../art/forest01/forest-spirit-2d-head-review.mp4)
- 轻跳关键图：[初步屈腿](../../art/forest01/forest-spirit-2d-hop-soft-crouch-v1.png)、[四爪着地蓄力](../../art/forest01/forest-spirit-2d-hop-deep-crouch-v1.png)、[空中收腿](../../art/forest01/forest-spirit-2d-hop-airborne-v1.png)；[轻跳动作评审短片](../../art/forest01/forest-spirit-2d-hop-review.mp4)

这套图已接入当前仅供对照的旧版场景 `scenes/forest01_2d_lab.tscn`。轻点头部触发局部点头，并在回应中短暂闭眼；横向划过头部触发摇头，点按身体触发两次舔毛，向上划过身体触发轻跳；待机眨眼用约 0.24 秒完成闭眼和睁眼过渡。闭眼只混合眼周区域，身体和尾巴保持原画稳定。站立与坐下之间增加了屈腿、双前爪撑地坐下和单爪初抬姿势，回站时反向使用；抬爪和收爪也经过胸前中间姿势。舔毛与轻跳评审短片都按 60 fps 重新录制，但关键帧之间仍有可见的轮廓跳变。所有姿势按脚掌落点调整了纵向位置。两次舔舐现在只在口鼻与前爪局部渐变，身体和尾巴保持同一坐姿图层。轻跳按“站立→初步屈腿→四爪着地蓄力→前爪抬起、后爪蹬地→空中收腿→反向落地”播放，评审短片按 60 fps 录制，离地高度与阴影同步；关键图切换仍能看出角色细节变化，尚需统一轮廓与更细的动作帧。待机使用局部着色器轻微移动头、胸口和尾巴，脚掌保持不动。脚边叠加一层稀疏[森林前景草丛](../../art/forest01/forest-floor-foreground-v1.png)，并用渐隐接触阴影衔接地面。透明素材边缘的低透明度红黄残色在渲染时过滤，源图仍保留以便后续美术修复。点头与摇头是 2D 局部形变，不能表达真实的头部立体转向。当前坐下、抬爪和起身仍有整张姿势切换，只是动作评审稿；后续需统一身体细节、色彩、边缘与动作间距。若直接交叉淡化大幅不同的姿势，会出现双影，不算自然动画。

## 2D 实验结论

`scenes/forest01_rig_experiment.tscn` 曾被设为默认入口，但用户评审认为造型和动作均不达标，现已撤回。切片 IK 虽消除了整图换姿势的离散跳帧，却产生关节接缝、四足姿态和接地重量感问题。`scenes/forest01_2d_lab.tscn` 仅作旧版交互基线，也不是角色质量目标。接近真实且可 360° 旋转的宠物改按[3D 技术调研](character-tech-research-2026-11-26.md)推进。

## 首个可评审 demo 的最低验收

1. 森林场景中的宠物站立与待机有轻微自然运动，不是整张图机械缩放。
2. 眨眼、点头、摇头在手机原尺寸能看清；动作结束姿态稳定。
3. 舔毛含坐下、抬爪、两次真实接触和恢复，口舌、前爪与身体在连续帧中保持一致。
4. 轻跳有蓄力、腾空、着地；脚掌和地面、阴影同步。
5. 触摸、连续轻点、拖动和中断不会留下错误表情或半截动作。

## 引擎与资产选择依据

Godot 自带 `AnimatedSprite2D`、`AnimationPlayer`、2D 骨骼及混合逐帧/切片动画的能力，足以验证这一版。[Godot 逐帧动画文档](https://docs.godotengine.org/en/4.5/tutorials/2d/2d_sprite_animation.html)、[Godot 2D 骨骼动画文档](https://docs.godotengine.org/en/4.5/tutorials/animation/cutout_animation.html)。Spine 有官方 Godot runtime，但要先解决角色画风与动作帧，暂不增加编辑器和授权依赖。[Spine 官方 runtimes](https://en.esotericsoftware.com/spine-runtimes)。
