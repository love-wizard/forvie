# Forest 01 角色方向与实验记录

**2026-12-11 当前交付状态：**iOS 正式入口仍使用 31 骨、14,958 面的 v10 森灵母资产 `ForestSpirit.usdz`。分离脸板的 D06 眨眼已用于[自动待机](candidates/expression-eye-v1/review-v10-skin/simulator/blink-production-auto-v1-phone.mp4)与[抚摸舒适反馈](candidates/expression-eye-v1/review-v10-skin/simulator/petting-face-v1-phone.mp4)；耳尖触摸使用 [EarTouch v4](candidates/interaction-ear-v1/README.md)；正面预览通过模拟器检查，但[侧面实际触摸](reviews/ear-touch-side-20261211/README.md)在手机尺寸下反应太轻，侧面视觉验收未通过；[侧向耳轴试稿](reviews/ear-axis-probe-20261211/README.md)在近景更清楚，但手机尺寸下仍不够明显，也未替换正式资源。[新版环顾](candidates/idle-look-around-v1/README.md)已在模拟器通过正式待机入口的播放和回正检查；[身体轻点打断](reviews/ambient-interrupt-20261211/README.md)已增加手机画面可见的短暂闭眼，[连续两次身体轻点](reviews/body-touch-repeat-20261211/README.md)也在正面模拟器看到两次独立闭眼和最终恢复，但侧面、三分之四和真机仍未验收。跑步和跳跃尚无通过视觉验收的正式动作：跑步候选仍像弹跳；[原地跳跃 v11](candidates/locomotion-v1/README.md#in-place-jump-v11-earlier-visual-gate)虽然在模拟器中完整播放，但空中后腿过直，预备帧还有 2.53 cm 的新网格穿地。其他表情、交互及真机验收仍未完成。不要把 Debug 预览、USDZ 校验或测试通过计为生产验收。可复现的[眨眼流程](candidates/expression-eye-v1/README.md)和[灵宠制作 skill](../../.agents/skills/build-wildbound-pet/SKILL.md)已保存；下文保留早期探索历史，不代表当前交付状态。

后腿的[双轨截面补片](candidates/locomotion-v1/hind-surface-rebuild-brief-v1/cross-section-review-v1/README.md)已与原母版同机位对比：即使 67 边界和非流形计数不变，中性站姿与空中姿势仍露出撕裂小腿。已否决该候选；下一步重新选取完整内外腿层及髋、足连接，再进行可变形表面重建。

2026-12-11 补充了[完整后腿切口与折腿对照](candidates/locomotion-v1/hind-surface-rebuild-brief-v1/circumferential-cut-v1/README.md)：选到 296 面、单一 24 边髋部切口；封闭试管腿虽没有旧补片的开放撕裂，但髋部尖刺和圆筒脚掌不合格。原母版单独朝负方向弯后膝能收腿，说明动作控制方向也有问题；把这一角度叠加到 v11 跳跃后，空中轮廓仍不合格。两项试验均未替换正式资产。下一步先联动上、下后腿与躯干做完整跳跃姿势，再判断是否必须改母版表面，同时修复预备帧穿地。

**当前角色标准是用户最新提供的 [Forest Spirit 角色设计圣经 v1.0](wildbound-forest-spirit-design-bible-v1.png)**：同一只森灵的四视、结构比例、模块化耳/尾/额饰、森林绿配色、表情、触摸姿势、骨骼预算和成长继承。先按[三阶段计划](../../specs/001-wildbound-life-lab/three-stage-production-2026-11-26.md)完成可编辑 3D 资产，再进入 iPhone 生命感和 100 个体实验。以下旧设定板、2D 样片、Pixal3D 与赤狐换色均为历史试验。

当前优先外形母体是 [TRELLIS.2 贴图 GLB](candidates/trellis2-forest-spirit-v1.glb)和[完整打包的 Blender 源文件](candidates/trellis2-forest-spirit-source-v1.blend)；[四方向渲染](candidates/trellis2-forest-spirit-v1-negative-y.png)已供评审，用户反馈“看着不错”。[3D 候选记录](candidates/README.md)还保留 Hunyuan、Pixal3D 与旧绑定实验。TRELLIS.2 目前只有外形与材质，尚未完成可变形拓扑、骨架、表情和自然动画，阶段一仍在制作。

![Wildbound 角色设计圣经](wildbound-forest-spirit-design-bible-v1.png)

![Wildbound 森林伙伴主视觉设定](wildbound-companion-concept-board.png)

当前 2D Godot 样片使用这一角色方向：[场景截图](forest-spirit-2d-scene-review.png) · [眨眼评审短片](forest-spirit-2d-blink-review.mp4) · [舔毛动作评审短片](forest-spirit-2d-groom-review.mp4) · [点头摇头评审短片](forest-spirit-2d-head-review.mp4) · [轻跳评审短片](forest-spirit-2d-hop-review.mp4)。画面已换回枝角、苔绿身体与金色护符；增加了站立到坐下的双前爪撑地及初抬爪过渡、局部待机运动、摸头时的短暂闭眼反馈、增加蹬地中间姿势的屈腿、离地、空中收腿轻跳、脚边草丛前景和柔和接触阴影。舔舐时口鼻与前爪局部渐变，身体和尾巴保持稳定；坐下、抬爪、起身及轻跳切姿势时仍有跳帧感，需要更多同角色中间帧和自然肢体过渡。

## 分层 2D 动画实验

[分层轻跳评审短片](forest-spirit-2d-rig-hop-experiment.mp4)、[头部回应短片](forest-spirit-2d-rig-head-experiment.mp4)、[待机短片](forest-spirit-2d-rig-idle-experiment.mp4)、[舔胸毛短片](forest-spirit-2d-rig-groom-experiment.mp4)和[静态截图](forest-spirit-2d-rig-scene-review.png)使用[部件图](forest-spirit-2d-rig-parts-v1.png)、[独立头颈](forest-spirit-2d-rig-head-v1.png)、[闭眼表情](forest-spirit-2d-rig-head-blink-v1.png)、[舔毛表情](forest-spirit-2d-rig-head-lick-v1.png)和[独立躯干](forest-spirit-2d-rig-torso-v1.png)组装同一只森灵。实验场景将四条腿分为上下段，使用各脚掌的收腿目标求解肩与膝关节，再通过脚踝控制脚掌朝向，并连续驱动头、尾巴和身体高度；轻跳曲线已收小外展幅度并修正膝关节从完全伸直起弯的角度突变。待机时连续驱动胸腔呼吸、轻微抬头与摆尾，四只脚掌保持原地接触。身体轻点触发低头舔胸毛：舌头和闭眼仅在脸部局部混合两次，头部靠近胸毛后回正。它验证了分层绑定可以避开整张角色图的跳帧，但关节接缝与脚掌朝向仍不自然，静态比例和原始角色图也未完全一致；用户评审否决了这套切片 IK 的观感；已撤回默认入口，仅保留为失败基线。

## 历史造型与 3D 实验

![Forest 01 早期棕色造型探索](concept-v2.png)

![Forest 01 表情与舔毛姿态参考](forest01-expression-groom-sheet-v1.png)

`concept-v2.png` 是 2026-11-25 生成的角色方向图；`concept-v1.png` 保留第一轮对比。两张图用于讨论造型、比例和材质，**不是 3D 模型、精确正交视图或可直接绑定的建模蓝图**。同一张图中的细节可能不一致，正式建模需重新绘制前、侧、背三视图并校正结构。

`forest01-expression-groom-sheet-v1.png` 是同一角色的放松、好奇、愉悦、闭眼、惊讶和舔前爪参考。它展示希望达到的脸部层次与接触关系，不是已实现的动画；舔毛姿势仍需在 3D 中按四足关节和实际接触点校正。

首个正式角色按 [`CHARACTER_PRODUCTION_PACKAGE.md`](CHARACTER_PRODUCTION_PACKAGE.md) 分阶段制作和验收；其中明确了灰模、拓扑与面部控制、动作及 Godot 接入的交付点。现有 Pixal3D 网格只作造型参考，不再作为正式角色底模。

`reconstruction-input.png` 是从概念方向生成的单角色透明图。2026-11-25 使用 Hugging Face Pro 登录后的 Pixal3D API 完成网格提取，原始文件是 [`pixal3d-forest01-original.glb`](pixal3d-forest01-original.glb)（约 97 万面、无骨架）。[`pixal3d-preview/`](pixal3d-preview/) 保存了八视角预览；`pixal3d-review-{front,right,back,left}.png` 是从实际 GLB 在 Blender 中渲染的四方向检查图。演示用模型经 Blender 简化到约 24 万面，再制作 12 骨的初版四足骨架与 `Idle`、`Look`、`Held`、`TurnHop` 动画。四条腿的下肢骨骼分别继承对应上肢骨骼，支持关节连续弯曲。可编辑工程是 [`forest01-rig-review.blend`](forest01-rig-review.blend)，Godot 使用 `apps/godot/WildboundLifeLab/assets/models/forest01-pixal3d-rigged.glb`。导出与绑定脚本分别在 `script/export-forest01-pixal3d.py`、`script/build-forest01-rig.py`；后者会检查头、尾和四肢权重覆盖。

Pixal3D 原始材质把毛发设为金属，导致 Godot 中偏暗且斑点突出。绑定脚本在演示模型中将毛发改为非金属、粗糙度 0.85，并相应重调灯光；原始 GLB 保持不变。贴图中的少量深色点仍需正式纹理修饰。

[`forest01-turntable-review.mp4`](forest01-turntable-review.mp4)、[`forest01-return-review.mp4`](forest01-return-review.mp4) 和 [`forest01-side-return-review.mp4`](forest01-side-return-review.mp4) 是 Godot 实际运行画面的转台、背向与侧向回正短片；`godot-look-preview.png` 展示触摸后的抬头回应。回正动作先压低身体，在离地阶段转向，再落地停稳；四肢有轻微错位，阴影随高度变化。此版可验证真实 360° 与基础骨骼运动；脚掌接地、收腿、落地重量感和表情仍需美术审核与打磨。骨架权重由空间规则生成，当前拓扑也只是简化网格，不能视为量产绑定。

另用 Autorig Workbench 的 fox 模板对模型副本做了 49 骨绑定与 Jump 动作实验。该工具审计为 `FAIL`（4.09% 权重溢出、1073 处网格撕裂）；实际渲染中的 Jump 是空中翻滚，不符合轻跳回正，因此没有接入演示工程。当前演示骨架的下肢已改为真正的关节屈伸轴，回正动画在 Godot 中直接采样，避免混合状态压住骨骼动作。角色脚部仍会出现拉伸，需要重新拓扑与人工权重修整。

最新一次将四条腿的骨骼中心改为网格实际脚掌位置，修正了原先左右腿共用对称坐标导致的牵拉；Godot 里的骨骼动作与离地回正已重新录制在 `forest01-return-review.mp4`。原始 GLB 约有 2.1 万个互不相连的网格块，自动权重在体素合并后的副本上仍失败；体素副本虽保住轮廓，但贴图发白、肩腿过渡依然生硬，因此未替换演示资产。若要达到游戏角色品质，需要重新拓扑、UV、手工蒙皮和独立设计的动作片段，而不是继续调这套自动生成的碎片网格。

另将 Bake3D 的可商用 CC BY 狐狸作为绑定质量对照接入同一 Godot 场景，使用 `WILDBOUND_REFERENCE_FOX=1` 查看；素材和授权见 [`reference/README.md`](../../apps/godot/WildboundLifeLab/assets/models/reference/README.md)。它有 29 骨和三段动作，肢体变形较干净，但造型过于简单，与 Forest 01 世界不融合；`bake3d-rig-reference-preview.png` 和 `bake3d-rig-reference-return.mp4` 可并排评审。它没有原生跳跃片段，回正视频的离地仍由 Godot 根节点控制。体素副本还尝试了四边面重布线，工具因表面条件不满足而拒绝，未得到可用的新拓扑。

还在体素副本与当前简化网格上试了 [MeshRig 的体积测地权重算法](https://github.com/Stuyk/meshrig)。两次运算均覆盖全部顶点，也能导出带动画的 GLB；逐帧渲染仍出现前腿细长、肩部过渡生硬，未达到替换条件，因此默认角色仍使用原来的手工空间权重。这说明单纯换自动权重不足以解决现有网格的动画品质，下一轮应优先做规范拓扑与更完整的四足关节结构。

使用 [RigAnything](https://github.com/Isabella98Liu/RigAnything) 对同一角色做了自动骨架实验。约 1.6 万面简化版能导出 28 骨和程序待机动作，但毛发变为粗糙碎片，动作幅度也很小。保留几何细节的版本导出了 48 骨与待机动作，文件在 [`forest01-riganything-full-experiment.glb`](forest01-riganything-full-experiment.glb)；[`riganything-full-side-review.png`](riganything-full-side-review.png) 和 [`riganything-full-idle-review.png`](riganything-full-idle-review.png) 是实际 GLB 的渲染。该版出现前肢抬起、身体歪斜和脚掌离地，不能用作正式角色或替换 demo。UniRig 的公开演示任务则在排队后取消，未得到资产。这两次检查进一步确认当前重建网格需要人工拓扑和蒙皮修整。

场景已加入能接收角色实时阴影的 3D 地面，以及前景的 3D 苔石；素材来源和 CC0 许可见 Godot 的 [`terrain/README.md`](../../apps/godot/WildboundLifeLab/assets/terrain/README.md)。远处森林仍是一张背景图，角色与远景的光照、景深和透视没有真正统一；这只是一轮场景融合验证，不应当作完整 3D 关卡或最终视觉质量。

本轮又加入四株 3D 蕨叶作为前后景遮挡，并把 `Idle` 扩为 3 秒的呼吸、抬头和缓慢摆尾循环；`forest01-idle-review.mp4` 是 Godot 实际待机录屏，`godot-idle-tail-right.png`、`godot-idle-tail-left.png` 是两个相反摆尾相位的截帧。转台和回正视频也已用最新场景重录。参考狐狸上尝试加毛簇与嫁接 Forest 01 尾部毛发，渲染均出现明显的贴片感或材质接缝，未接入工程。

最新动作实验将骨架扩到 16 骨，为四足增加脚掌骨，并导出 `Nod`、`Shake`、`Groom`，另在原网格的眼部碎片上制作 `Blink` 形态键。Godot 中轻点宠物会交替点头和摇头，待机也会触发；眨眼按节奏播放。实际截图见 [`godot-nod-review.png`](godot-nod-review.png)、[`godot-shake-review.png`](godot-shake-review.png)。`Groom` 目前只是低头梳理的姿态，截图在 [`godot-groom-experiment.png`](godot-groom-experiment.png)；没有舌头与毛发接触，抬爪版还出现网格牵拉，因此未接入交互。`Blink` 在当前尺寸下变化很弱，不能算完成的表情。回正视频已按新骨架重录，但后腿屈曲时仍有不自然的拉伸；本轮没有达到正式游戏角色的动画质量。

又试了连续表面传权：`script/experiment-cage-weights.py` 从当前可编辑模型生成约 2700 顶点的体素表面，在连续表面上计算骨骼权重，再传回保留原贴图的高细节网格。实验资产是 [`forest01-cage-weights-experiment.glb`](forest01-cage-weights-experiment.glb)，Godot 截帧见 [`cage-weights-jump-review.png`](cage-weights-jump-review.png) 和 [`cage-weights-groom-review.png`](cage-weights-groom-review.png)。它保住静态外观，部分关节稍平顺，但跳跃的脚掌形状、后腿拉伸及舔毛接触仍未解决，故默认角色不变。下一步需要重新制作连续可变形的腿、脸和口部拓扑，再手工修权重与动作。

还用同一脚本生成了约 1.8 万顶点的纯连续网格，[`topology-preview.png`](topology-preview.png) 是 Godot 实拍。它能保住大体狐狸轮廓，但丢失脸、爪、毛发和尾部的设计细节，因此不能直接替换角色或靠烘焙贴图达到目标。源文件保存在 [`forest01-topology-preview.glb`](forest01-topology-preview.glb)，仅供后续人工重建时参考体量。

眼部又做了放大排查：原来的 `Blink` 形态键只移动眼部碎片，主体贴图里的黑眼仍在，因此实际闭眼不清楚。试过独立 3D 眼睑覆盖，但 [`eyelid-overlay-rejected.png`](eyelid-overlay-rejected.png) 显示明显贴片边缘，未纳入默认资产。正式重做要求、动作与逐帧验收见 [`PRODUCTION_BRIEF.md`](PRODUCTION_BRIEF.md)。

2026-11-26 又做了一版局部替换实验：保留原始高细节脸、胸毛、身体和尾巴，用体素连续表面重建四条腿的中段，并将原贴图颜色投射到新网格。生成脚本仍是 `script/experiment-cage-weights.py`，设置 `WILDBOUND_HYBRID_LEGS=1 WILDBOUND_CAGE_COLOR=1 WILDBOUND_CAGE_VOXEL=.015` 可复现。候选 GLB 位于 Godot 工程的 `assets/models/forest01-hybrid-legs-experiment.glb`；[`forest01-hybrid-static-experiment.png`](forest01-hybrid-static-experiment.png) 与 [`forest01-hybrid-return-experiment.mp4`](forest01-hybrid-return-experiment.mp4) 是同一森林场景实拍。前腿静态轮廓较顺，但起跳时仍有肩部接缝、脚掌变形，后腿落地不稳定。它也没有解决眼睑、口舌与舔毛接触，因此仅可通过 `WILDBOUND_FOX_MODEL_PATH=res://assets/models/forest01-hybrid-legs-experiment.glb WILDBOUND_USE_VERTEX_COLOR=1` 评审，不替换默认模型。

另尝试将原网格 UV 按最近三角面投到更密的连续体素网格（约 2.9 万顶点）。[`uv-projection-rejected.png`](uv-projection-rejected.png) 是 Godot 实拍：脸和胸毛的纹理出现碎裂与错位，说明原网格数万块碎片的 UV 不能这样直接迁移。已删除该候选 GLB 和实验代码；这条自动重建路线不再作为表情与舔毛的制作基础。

## 造型目标

- 四足动物的自然比例，背线与尾巴在远景有辨识度；避免大头短腿的玩具感。
- 克制的琥珀色眼睛、层叠耳缘、胸部短绒、肩背少量苔色纹理；保持可亲近但不过度拟人。
- 侧面和背面都要完整设计。背面不能只靠正面纹理拉伸，尾根、后腿和肩胛要能支持 360° 观看。
- 毛发用分组造型、材质和少量可控的次级运动表达；移动端先不依赖实时逐根毛发。

## 建模与绑定交付

1. 提供可编辑源文件与导出的 GLB/FBX，包含模型、UV、贴图、材质和统一骨架。
2. 独立控制头颈、耳根、眼睑、眼球、尾根与尾段；四肢关节位置符合自然落脚。
3. 交付待机、呼吸、眨眼、注视、走步、蓄力、轻跳、落地、转身回正片段。动作既能从背面回正，也能从任意侧向自然接续。
4. 所有片段在同一坐标、尺度、骨架上导出；说明根运动由动画还是运行时驱动。脚掌接地与阴影同步，不滑步、不瞬间扭转。
5. 附 360° 转台和背对后回正的短视频，先过视觉评审，再接入 Godot/Unity 交互工程。

## 本轮状态

已取得 Pixal3D 原始 GLB，完成 Blender 四方向检查，并将 16 骨实验角色、点头、摇头、待机、回正与触摸反馈接入 Godot demo。下一道交付是规范拓扑与人工蒙皮、自然的四足起跳和落地、清晰的眼睑/口部表情，以及真正带接触关系的舔毛动作。目前的短片是动作评审稿，不代表正式动画质量。
