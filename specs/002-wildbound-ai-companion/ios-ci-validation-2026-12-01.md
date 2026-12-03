# iOS CI 验证记录：2026-12-01

## `b93d700` GitHub 运行

- iOS Actions 运行 `46591724060`：168 项中 164 通过、4 失败；失败结果包 `ios-test-results`，artifact ID `15461665408`。后端与 Godot 同提交的工作流通过。
- `testDeletedStoryMemoryStaysGoneAfterOfflineRelaunch`：最后一条断言检查所有记忆的删除按钮；已改为保存本次删除的记忆 ID，并仅检查该 ID。另在本机复测时观察到第一次“记住故事”点击无结果，定向 UI 用例现会在确认无结果后重试一次。改动见 `e4af88b`；本机该用例退出码 0。此记录不代表云端复测通过。
- `testBodyTapWagsSkinnedTail`：触摸已到达，辅助功能状态曾为 `Tail wagging`；最终是 `Animated, tail motion finished`，未达到要求关节实际转动的 `Animated, tail motion complete`。不能只延长等待或接受触摸事件作为动作通过。
- `testEarTipTapMovesEarsAndReturnsToIdle`：触摸已到达，状态曾为 `Ear tip touched, ears listening`；最终回到 `Animated, reactions ready`，未观察到耳关节完成状态。失败截图可见点击式台词出现，但不证明耳朵动画完成。
- `testForestSpiritV13FullJumpProbeLoadsAndMovesRoot`：预览加载并收到跳跃按钮操作，失败截图显示 `Jump root did not move`。需检查该 CI 运行环境中的实际骨骼/根节点动画，不能把预览加载当作跳跃通过。

本机为 Xcode 26.6、iOS 26.5 模拟器；上述 GitHub 运行使用 iPhone 17、iOS 26.4.1 模拟器。平台或负载差异是待验证假设，不是已确定根因。`e4af88b` 的 iOS CI 运行 `46597595498` 启动时仍在进行；以前一次运行的结果为依据，不提前宣称绿色。

## 后续定向验证

- `219a8bf` 的 GitHub 跳跃单项运行 `46598359690` 通过，说明 `b93d700` 的完整回归失败不能仅凭单项重现；仍需看完整套件和重复运行，不能把一次通过解释为根因消失。
- `64ccde9` 将跳跃根节点检测从固定 0.55 秒读数改为整段片长采样，检测到超过 4 cm 的真实位移才报 `Jump moved`，并在动作结束后保留结果供 UI 测试读取。本机两项跳跃 UI 用例 2/2 通过；该提交的 GitHub 单项运行 `46599308473` 和完整运行 `46599293515` 在记录时尚未结束。
- `46599308473` 后来失败。结果包 artifact `15463656377` 的截图显示测试读取时状态已变成 `Animated, jump ready`；XCTest 在点击约 2.9 秒后才开始等结果，原实现的结果保留窗口已结束。后续改动让测得的位移结果保持到下一次操作，普通跳跃同时标记待机已恢复；本机两项跳跃用例再次 2/2 通过。此证据只能确认状态窗口问题，不能代替 CI 对骨骼位移和画面可见性的验收。
- `e4af88b` 的完整运行 `46597595498` 结束为 163/168，通过 163、失败 5：背拍预览、身体摇尾、耳尖、整包跳跃、摸头好奇。跳跃失败先在 `Full jump probe ready` 等待 25 秒处发生；结果包层级快照同时出现预览 ARView 的旧 `Animated, jump ready` 与新 `Full jump probe ready` 值，说明测试所读节点可能过期。改用控制器驱动的屏幕状态文本做预览断言，仍须通过实际动作门槛。摸头和背拍的短暂中间状态也会在 XCTest 点击返回前消失，需单独设计可复核的动作与视觉验收，不能仅延长等待后宣称通过。
- `7f2831f` 的 GitHub 耳尖单项 `46601418734` 通过，身体摇尾单项 `46601412339` 失败；后者读到 `Nodding, head moved`，说明测试触点未稳定触发身体反应，随后被待机点头占据。根据手机尺寸截图把用例触点从前腿缝附近移至胸部，并保留尾关节实际转动断言；本机单项 1/1 通过，GitHub 复测仍待执行。
- `db46004` 的 GitHub 整包跳跃单项 `46603505631` 通过，测试仍要求加载后的根节点真实位移；稳定的 SwiftUI 状态消除了上次 ARView 重复节点造成的读取歧义。`e0ce846` 的身体摇尾云端单项 `46604103854` 已启动，完整 iOS 回归仍在运行。
- 摸头动作由单点 0.85 秒采样改为整段片长采样，完成结果保持到下次动作；UI 用例仍要求超过 10 度的真实头关节变化和恢复到待机。本机定向 XCTest `Test-Wildbound-2026.12.01_16-15-11-+0800.xcresult` 为 1/1 通过，云端完整回归尚未覆盖这次改动。
- 背拍预览改为在动作结束后保留闭眼且恢复睁眼的结果，仅当闭眼纹理确实设置、随后恢复开放状态才报告通过；真实背部触摸另有动作峰值和恢复截图用例。本机定向 XCTest `Test-Wildbound-2026.12.01_16-18-33-+0800.xcresult` 为 1/1 通过；云端复测仍待完成。
- `c2b87d3` 的云端背拍单项 `46605928216` 在编译阶段失败：分片暂存时把预览收尾条件误放到待机收尾，产生 `motion` 未定义。`620db22` 已把条件移回预览收尾，云端 `46608601188` 待复测。此前本机工作区的预览代码位置正确，单项通过不代表错误提交可编译。
- `e0ce846` 的云端身体摇尾单项 `46604103854` 仍失败；失败录像出现身体点击台词，说明点击确实进入身体回调。XCTest 的 `press` 从事件合成到返回等待约 50 秒，最终只读到后续的 `Animated, reactions ready`。为该交互单项加入调试启动参数，关闭与触摸无关的随机待机动作，仍要求尾关节位移超过原门槛；本机单项通过，云端待复测。
- 本机包含共享工作区美术预览改动的完整 iOS 回归为 169/171，通过构建，访问历史开关和研究摘要导出两项失败。设置页开启历史时，父视图的 `@AppStorage` 可能尚未同步，现用开关事件的显式值记录首访；两个定向 UI 测试均通过。完整回归需重跑。
- `940128e` 的云端身体摇尾单项 `46609376865` 通过，测试仍要求尾关节真实位移。`620db22` 背拍单项 `46608601188` 已编译，但在模拟器 App 启动阶段超时，未进入测试逻辑；需以最新完整回归或重新启动单项确认动作。
- 含共享美术预览工作区的本机完整 iOS 重跑为 169/171，访问历史两项已通过；余下“反向回望尾尖”和“抬爪后身体触摸”两项失败。它们分别受待机时序与前腿间隙触点影响；现只在这两项定向用例关闭随机待机，并将第二次身体点击移至可见胸部，真实回望、尾关节和抬爪动作断言保持。两项本机定向 XCTest 均通过，完整回归与云端仍待复测。
- `6525b80` 后按标准 `./script/test.sh` 在 `xvideo` 环境重跑本机完整 iOS 回归，结果包 `Test-Wildbound-2026.12.01_17-00-46-+0800.xcresult` 为 **171/171 通过**、脚本退出码 0。该工作区含尚未提交的宠物美术预览测试，比仓库提交多几项用例；此结果不替代 `6525b80` 的 GitHub 完整回归。
- `6525b80` 的 GitHub 完整 iOS 运行 `46612209139` 首次失败时测试步骤未启动；GitHub 注解为托管 macOS runner 多次未接单。同一运行第二次尝试已完成，GitHub API 返回 `status=completed, conclusion=success, run_attempt=2`（更新时间 `2026-12-01T09:40:49Z`）。Backend/Godot CI 在 `940128e` 通过。

## 2026-12-02 后续回归

- `a48dba3`、`1a896f4`、`6ecaa9a` 的完整 iOS 云端运行 `46619992538`、`46624881816`、`46630257914` 均在 UI 测试步骤失败，不能沿用 `6525b80` 的绿色状态。最新一次结果包 artifact `15481985428` 为 **173/175 通过**：`testBodyTapWagsSkinnedTail` 与 `testEarTipTapMovesEarsAndReturnsToIdle` 失败。Backend/Godot 在最新提交均通过。
- 最新结果包的身体点击调试层级显示 `Tail responded`，即尾关节采样已超过动作门槛，但测试在 4 秒内等不到 `Animated, tail motion complete`。耳尖测试失败后的层级已回到 `Animated, reactions ready`，而完成状态只保留 1.5 秒；测试可能错过短暂状态。两条用例在 `6553670` 的云端聚焦运行 `46791855359`、`46792403893` 各自通过，因此单项绿色不能替代完整回归。
- `6553670` 的 iOS 工作流在失败时直接输出 `xcresulttool` 摘要和断言，避免仅有失败名称。完整运行 `46791841715` 为 **174/175**：摇尾和耳尖均通过，唯一失败为 `testLocalVisitHistoryCanBeTurnedOffWithoutRemovingPet`，快速将历史开关打开又关闭时仍读到 `1`。测试改为等开启状态稳定、重新打开设置页以取得更新后的开关控件，再关闭并检查重启后仍为 `0`；不跳过删除行为验收。下一修正还保持真实尾骨和耳骨位移采样门槛，身体点击先确认 `Tail responded` 再等动作结束，耳尖完成结果延长可观察窗口；新代码的云端完整回归仍待确认。
- 上述时序修正后，本机 `./script/test.sh` 的结果包 `Test-Wildbound-2026.12.02_10-20-26-+0800.xcresult` 为 **175/175 通过**、脚本退出码 0；耳尖完成结果保持 5 秒后回待机，身体点击仍需先测得尾关节响应，再等动作结束。此本机结果不代替新提交的云端完整回归。
- 加入访问历史开关测试修正后的最终本机完整回归，结果包 `Test-Wildbound-2026.12.02_10-41-25-+0800.xcresult` 为 **175/175 通过**、脚本退出码 0、失败项 0。云端新提交仍须完成独立验证。
- `bad8b40` 推送到 `origin/main` 后，GitHub iOS 完整运行 [`46798331418`](https://github.com/love-wizard/forvie/actions/runs/46798331418) **通过**，`Test` 步骤成功，失败摘要与结果包上传步骤因无失败而跳过。同一提交的 Backend POC [`46798331438`](https://github.com/love-wizard/forvie/actions/runs/46798331438) 和 Godot [`46798331487`](https://github.com/love-wizard/forvie/actions/runs/46798331487) 亦通过。此结论只证明自动化门槛，真机与用户研究仍见 B0 验收表。

## 2026-12-03 主线回归

- `bf7ab628b563355296c397ad84d05365792e78a6` 的本机 `./script/test.sh` 结果包 `Test-Wildbound-2026.12.03_08-58-42-+0800.xcresult` 为 **177/177 通过**、失败 0；耳尖定向复测也通过。额外启动参数只关闭该用例的随机待机动作，仍要求观察到耳关节动作完成与恢复状态。
- 同提交的 GitHub 主线 iOS [`47009462424`](https://github.com/love-wizard/forvie/actions/runs/47009462424) **通过**；Backend POC [`47009462419`](https://github.com/love-wizard/forvie/actions/runs/47009462419) 和 Godot [`47009462399`](https://github.com/love-wizard/forvie/actions/runs/47009462399) 均通过。本机已跟踪 Python 测试 **294/294**、集成测试 **84/84** 通过。之前 `be96843`、`65fecb3`、`fc93e84` 的 iOS 完整运行曾出现不同的动画与表单触控时序失败；本次绿色仅证明该提交的自动化回归，不等于角色视觉、真机交互或 D1/D7 用户验收。
- `0f5f471` 的 GitHub 主线 iOS [`47017100361`](https://github.com/love-wizard/forvie/actions/runs/47017100361) 为 **174/177 通过**。失败的两项本地访问历史用例以短距离拖动原生开关，云端开关值保持 `0`；已将 UI 测试改为点击嵌套的真实开关控件，独立模拟器定向两项通过。另一项嘴部表情用例在 1.5 秒的状态窗口未观察到闭眼微笑；调试预览现延长保持与恢复后的观察窗口，正式体验时长不变。定向嘴部用例在本机复测通过，完整 `./script/test.sh` 结果包 `Test-Wildbound-2026.12.03_10-43-53-+0800.xcresult` 为 **177/177 通过**，Python 集成测试 **84/84** 通过；新提交的云端结果仍待确认。
- 合并 `ea7fd73` 森林灵耳部候选提交后，包含未跟踪美术源素材的共享 `main` 工作区完整 `pytest tests -q` 为 **298/298 通过**。隔离工作树缺少这些美术源文件，不能用其全套 Python 失败推断产品代码回归；GitHub Backend 工作流只运行集成、文档和实验定向测试，不能据其通过声称全部美术流水线测试绿色。
- `051a006` 的 GitHub 主线 iOS [`47025620337`](https://github.com/love-wizard/forvie/actions/runs/47025620337) 为 **176/177 通过**，唯一失败是 `testPilotSummaryExportRequiresLocalVisitHistory`：开关开启和导出入口出现均成功，关闭时第一次点击后仍为开启，导出入口仍显示。测试现于未切换时重新进入设置页并重新获取原生开关，最多尝试三次，最后仍要求关闭状态与导出入口消失；本机该用例连续两次通过，完整 `./script/test.sh` 结果包 `Test-Wildbound-2026.12.03_14-42-56-+0800.xcresult` 为 **177/177 通过**，Python 集成测试 **84/84** 通过。新提交云端结果仍待确认。同提交 Backend POC [`47025620333`](https://github.com/love-wizard/forvie/actions/runs/47025620333) 与 Godot [`47025620477`](https://github.com/love-wizard/forvie/actions/runs/47025620477) 均通过。
- `12f4ac5` 的 GitHub iOS 运行 [`47053781824`](https://github.com/love-wizard/forvie/actions/runs/47053781824) 为 **176/177 通过**，访问历史导出用例通过，唯一失败为 `testHeadTapShowsCuriousExpressionAndRecovers` 未在 5 秒内观察到 `Animated, curious motion complete`。该状态只在头关节位移超过 10 度后由动作收尾写入；现有 CI 摘要不能区分触摸未命中、关节未达门槛和随后状态覆盖，不能把失败直接归因于某一种情况。失败结果包 artifact `15694629996` 已上传；下载因本机传输过慢中止，未完成截图判读。同提交 Backend POC [`47053781496`](https://github.com/love-wizard/forvie/actions/runs/47053781496) 与 Godot [`47053781535`](https://github.com/love-wizard/forvie/actions/runs/47053781535) 通过。
- 仅增加 Release 模拟器验收文档的 `3cbf16c` 与 `12f4ac5` 使用同一 iOS 应用和测试代码；其 GitHub 主线 iOS [`47055847252`](https://github.com/love-wizard/forvie/actions/runs/47055847252) **通过**，`Test` 步骤成功；Backend POC [`47055847285`](https://github.com/love-wizard/forvie/actions/runs/47055847285) 与 Godot [`47055847139`](https://github.com/love-wizard/forvie/actions/runs/47055847139) 亦通过。一次失败一次通过说明该触摸/状态测试有偶发性，不能据绿色结果认定好奇动作在不同设备负载下始终可靠；真机视觉和误触验收仍待执行。
