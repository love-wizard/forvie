# Tide 02｜生产记录

## 2026-11-29 至 2026-11-30

用户确认[四视概念图](references/tide-spirit-turnaround-concept-v1.png)作为澜团的造型方向。固定身份和预算见[角色简报](CHARACTER_BRIEF.md)。Forest 01 的 iPhone 资产保持原样。

### 输入与来源

- [单角色 3/4 工作图](generation-inputs/tide-spirit-three-quarter-studio-v1.png)由已批准四视图派生，用于网格生成；它不是新的身份基准。
- [透明工作图](generation-inputs/tide-spirit-three-quarter-rgba-v1.png)经图像生成工具去背景；RGBA 1536 × 1024，角落 alpha 为 0。[1024 缩放输入](generation-inputs/tide-spirit-three-quarter-rgba-1024-v1.png)保留透明通道。
- 2026-11-30 使用 `script/generate-tide-spirit-trellis2.py` 向 Microsoft TRELLIS.2 Space 提交两种尺寸。会话能启动，但首次上传报 `httpx.WriteTimeout`，缩小后上传报 `httpx.ReadTimeout`。**没有得到原始 GLB**；不能给服务输出打分或假设其能保留造型。脚本和输入保留供重试。

### 与 Forest 01 相同的 TRELLIS.2 造型路线

- 2026-11-30 按用户要求回到第一只宠物使用的生成路线。定向直连 Space 后上传成功；预览返回，但 Gradio 自动下载大文件读超时。澜团专用脚本改为取得服务文件地址、用 `curl` 断点续传，并检查 GLB 头部声明长度。**原始 [TRELLIS.2 GLB](candidates/trellis2-tide-spirit-v1.glb) 已完整保存**：14,983,624 字节，SHA-256 `16ca0cbc13817f4f30e1f74336714a88ac7b8833743d4e351624ffcd4cc773dd`。[生成参数](candidates/trellis2-tide-spirit-v1.json)与 Forest 01 相同：seed 42、1024 分辨率、12 步、300k 减面目标、2048 贴图。
- [正面](candidates/trellis2-tide-spirit-v1-front.png)、[左侧](candidates/trellis2-tide-spirit-v1-left.png)、[背面](candidates/trellis2-tide-spirit-v1-back.png)、[右侧](candidates/trellis2-tide-spirit-v1-right.png)与 [3/4](candidates/trellis2-tide-spirit-v1-three-quarter.png)实拍保留了圆脸、短耳、四足、蓝青短毛、贝壳珊瑚饰物和扁尾，明显优于本地程序灰模。与已批准概念仍有差异：额头新月变成圆形亮斑，尾端新月几乎消失，背部毛束有深色碎纹；这三项进入手工修整清单。
- [原始 GLB 审计](candidates/trellis2-tide-spirit-v1-audit.json)：297,827 三角面、317,495 导入顶点、0 骨/形态键/动作。直接统计的 32,462 个组件包含 glTF 接缝拆点；[1e-6 焊接审计](candidates/trellis2-tide-spirit-v1-welded-audit.json)为 138,540 顶点、88 个真实组件，最大主体 136,691 顶点（约 98.7%）。可编辑、贴图打包的[高模 `.blend`](candidates/trellis2-tide-spirit-source-v1.blend)已存档，**仍是未绑定的造型源**。
- 依 Forest 01 方法对高模作 0.004 体素重建和 15k 减面，形成[连续低模试验](candidates/trellis2-tide-spirit-continuous-lod-v1.blend)：15,000 三角面、0 非流形边、最大组件占 96.1%。但[正面](candidates/trellis2-tide-spirit-continuous-lod-v1-negative-y.png)眼睛与口鼻形体崩失，[侧面](candidates/trellis2-tide-spirit-continuous-lod-v1-positive-x.png)毛层和尾根粗糙；GLB 导出还提示网格无效。**视觉否决，不用于绑定或手机端。** 下一步要局部重拓扑并转移色彩，而非直接全局体素化/减面。

### 本地造型灰模

- 可重建脚本：[`script/build-tide02-blockout.py`](../../script/build-tide02-blockout.py)。输出目录：[blockout-v1](blockout-v1/)，含可编辑 `.blend`、GLB、正/左/背/3/4 同光照渲染与 JSON 审计。
- 目测：圆耳、低矮四足和桨形尾在四角度可辨；前脸眼睛仍像附着件，腹胸与头接合生硬，背部色带和腿根过渡不自然，尾端标记在侧视难读，左肩贝壳/珊瑚只作插槽标记。这一版与已确认的丰满短绒造型有明显差距，**灰模视觉验收未通过**。
- [`GLB 结构审计`](blockout-v1/tide02-blockout-glb-audit-v1.json)：17,232 顶点、29,624 三角面、42 个分离组件、最大连通块只占顶点的 4.01%，0 骨、0 形态键、0 动作。它不能作为动画母体或 iPhone 包；后续须采用/重做连续主体网格、眼窝与可闭合眼睑、四肢关节和扁尾连接，再审计预算与屈腿变形。

### 连续网格试验

- [`script/build-tide02-continuous-probe.py`](../../script/build-tide02-continuous-probe.py)将灰模的头、躯干、四足与尾体素融合并减至 14,000 三角面；[Blender 源网格](continuous-probe-v1/tide02-continuous-probe-v1.blend)审计为 7,002 顶点、**1 个连通主体**、1 层 UV、1 材质。导出的 [GLB 审计](continuous-probe-v1/tide02-continuous-probe-glb-audit-v1.json)因 UV 接缝拆点报告 244 个组件，不能据此否定源网格的连续性。
- [正面](continuous-probe-v1/tide02-continuous-front.png)、[侧面](continuous-probe-v1/tide02-continuous-left.png)与 [3/4](continuous-probe-v1/tide02-continuous-three-quarter.png)显示体素融合去掉了部分硬缝，却仍有粗糙腿根、鼓起的口鼻和不自然的尾根。没有眼球、眼睑、可导出配色、骨架或动作；**视觉和绑定验收均未通过**。它只可作为雕刻/重拓扑形体参考。

### 当前验收状态

| 闸门 | 状态 | 证据 / 下一步 |
|---|---|---|
| 角色方向 | 通过 | 用户确认四视图，简报记录固定识别点。 |
| 统一四视模型 | 部分通过 | TRELLIS.2 高模保留主要身份；额头与尾端新月、背毛需修整。程序灰模与直接减面版视觉否决。 |
| 连续拓扑、UV、骨架与权重 | 部分通过 | 体素试验有一个连续主体和 UV；造型、关节环线、骨架、权重均未通过。 |
| 真实眨眼和动作 | 未测试 | 没有形态键或动画。 |
| USDZ / RealityKit | 未测试 | 没有达到可导出端上资产的模型。 |
| iPhone 模拟器与真机 | 未测试 | 不替换现有 Forest 01。 |

不把生产记录中的“概念批准”解释成灰模或可玩资产批准。

### 验证

- `conda activate xvideo && python -m pytest tests/test_tide02_assets.py -q`：4 项通过，核对已批准图片哈希、透明输入、灰模和连续网格试验输出。
- `conda activate xvideo && python -m pytest tests -q --basetemp=/tmp/wildbound-tide-pytest-20261130a`：85 项通过。此前使用共享默认临时目录的一轮测试出现旧测试找不到输出 JSON；同一 Blender 子命令及单项测试单独通过，隔离临时目录后的全套测试通过。
- CI 对应的 `./script/test.sh` 与 `./script/test-godot.sh`：均以退出码 0 结束。iOS 测试期间 Xcode 输出了 LLDB 版本快照警告，但测试命令完成。
- 仓库中没有 `backend/requirements.txt` 或 `tests/integrations`，因此仓库说明中的后端依赖安装与集成测试命令不适用于此工作区。

### 2026-11-30 本轮复核

- 澜团新增资产测试 `tests/test_tide02_assets.py`：**6 项通过**，覆盖 TRELLIS.2 原始 GLB 的完整哈希、四视渲染、焊接后主体比例、贴图打包源文件以及低模否决状态。
- 全套 Python 测试在同仓库另一项 Forest 01 工作进行期间运行：**90 项通过、1 项失败**。失败项为 `tests/test_pet_motion_pipeline.py::test_recipe_actions_match_existing_animation_frame_by_frame`，其新建 EarFlick 动作仅报告约 1.8°，未达该测试要求的 10°；不是 Tide 02 的测试或代码。没有在本任务中修改 Forest 01 的动作。
- 同时运行的 `./script/test.sh` 退出 65，多个现有 iOS UI 测试失败；当时另一个 `xcodebuild test` 进程使用同一个 `Wildbound Test iPhone` 模拟器，不能把这次并发结果当作 Tide 02 的端上验收。Tide 02 还未接入 iOS。
- 本轮测试临时目录占约 1.5 GB，已清理本任务创建的临时目录；仓库内候选资产保留。磁盘可用空间仍偏低，后续大型 Blender/模拟器测试需先确认容量。

### 2026-11-30 风格校正候选

- 用户指出澜团与 Forest 01 不像同一美术系列。对照发现差异主要来自生成输入：Forest 01 是清楚的手工塑形、大色块和片状层次，澜团原四视图偏写实短毛、圆眼与自然水獭比例。即使用相同 TRELLIS.2 参数，输出仍沿着输入图的写实毛发方向；背景、光照和展示尺寸也让差异更显眼。
- [风格校正三分之四视角候选](references/tide-spirit-style-aligned-three-quarter-v2-candidate.png)保留已批准的水獭轮廓、蹼足、扁尾、蓝青/珠白配色、额头与尾端新月和左肩贝壳珊瑚；改用森灵系列的较大形体、收敛的材质和明确眼睑。第一张校正图背部出现叶片样层次，已在第二张去掉，改为圆润的水纹起伏。此图是**未获用户确认的新风格候选**，不覆盖 v1 四视图，不作为自动替换现有 3D 高模的依据。

### 2026-11-30 已认可风格的 TRELLIS.2 v2 高模

- 用户回复“我觉得可以”，认可上面的风格方向。风格图已加入简报，原 v1 四视继续约束水獭身份。[透明 1024 输入](generation-inputs/tide-spirit-style-aligned-three-quarter-rgba-1024-v2.png)保留完整角色和 alpha。
- 使用与 Forest 01 相同的 TRELLIS.2 参数重生成；[v2 原始 GLB](candidates/trellis2-tide-spirit-style-aligned-v2.glb) 10,884,776 字节，SHA-256 `f7bb4f0094026ab898ee07ca464e61777fb24f65a9229e525b62a3302f15588b`，GLB 头长度校验通过。[生成记录](candidates/trellis2-tide-spirit-style-aligned-v2.json)记下输入、参数与分段下载方式。没有覆盖 v1。
- [正面](candidates/trellis2-tide-spirit-style-aligned-v2-front.png)、[左侧](candidates/trellis2-tide-spirit-style-aligned-v2-left.png)、[背面](candidates/trellis2-tide-spirit-style-aligned-v2-back.png)、[右侧](candidates/trellis2-tide-spirit-style-aligned-v2-right.png)、[3/4](candidates/trellis2-tide-spirit-style-aligned-v2-three-quarter.png)显示眼睛、口鼻、胸毛和整体体块更接近 Forest 01 的手工塑形语言，v1 的细碎写实毛纹已明显减少。
- 多视角仍有明确缺陷：额头与尾端青蓝新月均未生成；珊瑚在双肩重复，右肩还缺贝壳；背部水纹出现较硬的台阶。前视画面因原始模型朝向略偏而非严格对称。**不得据此宣称身份或模型验收通过。**
- [结构审计](candidates/trellis2-tide-spirit-style-aligned-v2-audit.json)：299,213 三角面，0 骨/形态键/动作；[焊接后拓扑审计](candidates/trellis2-tide-spirit-style-aligned-v2-welded-audit.json)：148,923 顶点、21 个组件，最大主体 142,679 顶点（约 95.8%）。[贴图打包 Blender 源](candidates/trellis2-tide-spirit-style-aligned-v2-source.blend)及 [报告](candidates/trellis2-tide-spirit-style-aligned-v2-source.json)已留存，仍是未绑定高模形体参考。
- 聚焦测试 `python -m pytest tests/test_tide02_assets.py -q`：**8 项通过**，覆盖新的参考图、透明输入、GLB 哈希、参数、结构审计、可编辑源和五视渲染。同期另一个任务反复运行 iOS `xcodebuild test`，磁盘可用空间曾降至 186 MiB；本轮未并发运行全套 Python/iOS/Godot 测试，也未修改 Forest 01 或手机 App。
- [标记修补试验](candidates/trellis2-tide-spirit-style-aligned-v2-identifier-review.json)尝试移除错误一侧饰物、将新月贴合到额头和尾部；[正面](candidates/trellis2-tide-spirit-style-aligned-v2-identifier-review-front.png)与[背面](candidates/trellis2-tide-spirit-style-aligned-v2-identifier-review-back.png)复核否决：额纹压到眼睛，尾纹落在尾根，另一侧珊瑚仍可见，焊接还损坏表面贴图。其 `.blend`/GLB 仅保留为失败证据，**不作为下一步绑定或导出来源**。下一步必须在连续低模/贴图阶段按四视定位并重建标记与独立饰物，不在原始高模上继续焊接凑补。

### 2026-11-30 iPhone 模拟器外观预览

- 按用户请求，曾将**未绑定的 v2 原始高模**临时导出为静态 USDZ。该包经 `usdchecker --arkit` 检查成功，在独立 iPhone 17 Pro 模拟器中由 RealityKit 加载。[模拟器实拍](../../artifacts/tide02-style-v2-simulator-preview.png)留作外观证据。独立工程、临时 USDZ 和模拟器现已撤回。
- 模拟器第一轮角度遮住尾巴；调整默认朝向和缩放后重新编译安装并截图，当前截屏能看到完整造型。静态高模仍缺额头/尾端新月，双肩饰物仍重复；**这只通过“模型可以在 RealityKit 加载并供外观评审”闸门**，不是性能、动画、正式接入或真机验收。约 17 MB、近 30 万三角面也不应作为最终移动端预算。
- 当时聚焦 `tests/test_tide02_assets.py` **9 项通过**；该测试中的临时 USDZ 检查已随撤回删除。主 App 的 UI 测试当时由同仓库其他任务运行，未并发启动 `./script/test.sh`；本次没有改动主 App 源码。

### 2026-11-30 预览路线撤回

- 用户指出独立预览没有第一只灵宠那样的真实动效，并明确要求参考 Forest 01 既有流程，不自行加临时效果。随后试加的整模摆动/缩放只能移动未绑定高模，不能驱动头、腿、尾或眼睑；**判为错误方向，已删除录屏和临时代码**。
- 上节所述的独立 `TidePreview` 工程、静态 USDZ 包及专用模拟器现已删除，不再作为交付或下一步接入路径；仅保留[静态模拟器截屏](../../artifacts/tide02-style-v2-simulator-preview.png)作为视觉证据。
- 后续严格依[第一只宠物案例](../../.agents/skills/build-wildbound-pet/references/forest-spirit-case.md)的已验证顺序：可变形连续主体与贴图、共享四足骨架和蒙皮、同一模型上的动作、USDZ 与 RealityKit 实际动作验证，再在原 Wildbound App 中做模拟器/真机评审。

### 2026-11-30 按 Forest 01 的网格闸门复核 v2

- 对用户认可风格的 v2 高模，按 Forest 01 用过的 0.004 体素重建并减到 15k：[拓扑报告](candidates/trellis2-tide-spirit-style-aligned-v2-continuous-lod.json)为 15,000 三角面、0 非流形边、最大连通组件 98.2%。但[正面](candidates/trellis2-tide-spirit-style-aligned-v2-continuous-lod-front.png)和[3/4](candidates/trellis2-tide-spirit-style-aligned-v2-continuous-lod-three-quarter.png)眼窝和眼球消失，GLB 导出提示网格无效。**视觉否决，不绑定。**
- 作为同一候选筛选步骤，也试了保留原始 UV/材质的 30k 直接减面：[报告](candidates/trellis2-tide-spirit-style-aligned-v2-direct-lod-30k.json)及[3/4](candidates/trellis2-tide-spirit-style-aligned-v2-direct-lod-30k-three-quarter.png)显示眼睛还在，但脸、脚、尾和背部出现大面积破面/贴图撕裂。**视觉否决，不绑定。**
- 两次实际输出都不能达到 Forest 01 已接受手机造型的质量。继续按该案例的局部脸部重拓扑与表面颜色转移方法制作可变形母体；没有可接受母体前，不做整模假动作或模拟器动效展示。
