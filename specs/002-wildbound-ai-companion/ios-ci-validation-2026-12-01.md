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
