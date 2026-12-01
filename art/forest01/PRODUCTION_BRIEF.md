# Forest 01 正式 3D 角色制作与验收

## 目标

制作一只可在手机竖屏近距离观看、真实 360° 旋转、能自然回应触摸的四足森灵。**造型以用户确认的 [`wildbound-companion-concept-board.png`](wildbound-companion-concept-board.png) 为准**：苔绿毛色、枝角、叶脉耳、肩背叶饰、金色护符、奶油色胸毛和长尾。旧的棕色 [`concept-v2.png`](concept-v2.png) 与 [`forest01-expression-groom-sheet-v1.png`](forest01-expression-groom-sheet-v1.png) 仅作四足比例与舔毛接触研究，不能覆盖主视觉。参考图都不是精确三视图或可直接导入的 3D 资产；建模前需校正正、侧、背三视比例，舔毛姿态需按四足解剖重新检查关节和接触点。当前 [`godot-demo-preview.png`](godot-demo-preview.png) 仅是场景与交互基线，不是角色质量基准。

## 为什么现有资产不能直接修成正式角色

- [`pixal3d-forest01-original.glb`](pixal3d-forest01-original.glb) 从单图重建，简化后仍约 26 万顶点、数万互不相连的毛发碎片。腿和脸没有适合连续变形的拓扑；骨骼转动时脚掌、腿根、脸部容易牵拉。
- 自动绑定与连续表面传权的实验都没有修好跳跃。实际回正见 [`forest01-return-review.mp4`](forest01-return-review.mp4)，连续表面传权见 [`cage-weights-jump-review.png`](cage-weights-jump-review.png)。
- 直接体素重建保留轮廓，却丢失眼睛、爪、耳缘和尾毛；见 [`topology-preview.png`](topology-preview.png)。
- 旧眨眼只变形独立眼部碎片，黑色眼睛仍画在面部主体贴图上。覆盖式眼睑在 [`eyelid-overlay-rejected.png`](eyelid-overlay-rejected.png) 中呈明显贴片边缘。正式资产需要可变形的眼睑、眼球与面部皮肤。
- 低头 `Groom` 只有姿态，没有舌头与毛发接触；见 [`godot-groom-experiment.png`](godot-groom-experiment.png)。
- 在现有闭口网格上试加下颌形态键、口腔和舌头后，舌头呈独立粉色椭圆，仍不接触胸毛；实拍见 [`mouth-groom-rejected.png`](mouth-groom-rejected.png)。该方案已撤回，不能算舔毛动作。正式资产需要张口时上下唇形成真实开口，舌根始终在口腔内，并能在实际接触点伸出。

## 模型与绑定交付

1. **连续主体**：头颈、肩、胸、腹、臀、四条腿和脚掌有可变形的连续拓扑；在肘、膝、踝、颌与眼周布适合弯曲的边环。可独立制作毛束，但毛束须随主体平稳变形，不能穿插或像平面贴片。
2. **脸部控制**：左右眼球或视线控制、左右上下眼睑、眉眼/颊部形变、可开合的口部与独立舌头。至少能表现放松、好奇、惊讶三种在手机尺寸下可辨的状态。眨眼必须盖住眼球并有自然闭合线，不靠让黑色眼贴消失。
3. **四足与尾巴**：每条腿有上段、下段、脚掌控制，脚掌能保持地面接触；尾根和尾端可错时摆动。耳根可独立轻动；抚摸和摇头时有轻微跟随。
4. **材质与来源**：提供可编辑源文件、贴图和导出 GLB；材质在 Godot GL Compatibility 中能保持清晰的毛发层次与非金属质感。所有外部素材写明来源、许可和署名要求。
5. **坐标与运行时**：统一骨架、比例、原点和地面高度；动作使用同一角色文件导出。说明根运动归动画还是运行时。保留可移动端优化的纹理与网格级别，并在目标 iPhone 上测量帧率、内存与 10 分钟稳定性后确定最终预算。

## 必须制作的动作

| 片段 | 可见关键姿态 | 接续与中断 |
|---|---|---|
| Idle | 呼吸、视线小幅游移、耳尾微动；周期变化 | 任意触摸可中断 |
| Blink | 双眼可略微错时闭合再睁开 | 与待机、注视兼容 |
| Look | 眼睛先看向触点，头颈随后小幅跟随 | 抓取或旋转优先 |
| Nod / Shake | 分别以颈部俯仰、左右转头为主，耳和胸毛轻微跟随 | 结束回到 Idle，触摸可中断 |
| Groom | 低头靠近胸毛或前腿，口张开，舌头实际接触目标两次后收回 | 中断时舌头收回、脚掌复位 |
| Crouch / TurnHop / Land | 压低蓄力、四肢折叠、离地、转向、四足落地、身体与尾巴回弹 | 背向和侧向均能回正，不出镜、不滑步 |
| Held / Release | 被提起时四肢与尾巴有受控滞后，放下时稳定接地 | 任意拖动速度都能回到稳定姿态 |

## 验收素材

- 在与 demo 相同的竖屏相机、森林光照下，提交正面、左右侧、背面静帧；再提交 Idle、Blink、Nod、Shake、Groom 和背向/侧向回正短片。
- 原尺寸 390 × 844 截图中，三种表情和闭眼状态可辨；放大检查眼睑、口部、耳缘与毛发没有贴片边、破面和穿插。
- 跳跃逐帧检查蓄力、起跳、腾空、落地；四足关节有合理弯曲，脚掌落地后不穿地、不滑动；尾巴全过程留在画面内。
- 动作互相切换、360° 手势旋转、连续轻点、长按拖放之后，角色都回到稳定待机，不留半开的嘴、伸出的舌头或错误姿态。

## 工程接入

Godot 工程在 `apps/godot/WildboundLifeLab/`，当前角色导出和骨架实验在 `script/build-forest01-rig.py`。完成正式资产后先用 `WILDBOUND_FOX_MODEL_PATH` 做同场景 A/B 评审，通过后再替换默认模型。执行 `./script/test-godot.sh`、`./script/test.sh`，并保留真机性能与录屏证据。

候选 GLB 可先运行 `blender -b --python script/audit-forest01-asset.py -- <候选.glb> <报告.json>`。当前基线在 [`current-asset-audit.json`](current-asset-audit.json)：16,973 个断开的网格组件，最大组件仅占顶点的 0.68%；虽有七个动作名和四足骨骼，只有 `Blink` 形态键，缺少张口、微笑、惊讶和舌头控制。该检查只筛出结构缺口，仍须用上面的逐帧画面验收变形、表情和舔毛接触。

现有免费参考狐狸的结构报告见 [`reference-asset-audit.json`](reference-asset-audit.json)：四足和耳尾骨骼较完整，但没有任何脸部形态键，只有注视、摆尾和行走片段，也不能直接替换 Forest 01。自动生成/绑定服务可用于产出候选底模，但不能从“已绑定”推断出眼睑、舌头和可接触的舔毛动作；正式替换必须通过本页的画面验收。
