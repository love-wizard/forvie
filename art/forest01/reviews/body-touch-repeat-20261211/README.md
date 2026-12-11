# 正式身体轻点连续打断验收：2026-12-11

在 iPhone 17 / iOS 26.5 模拟器的正式森灵入口，关闭随机待机动作后，对身体同一投影点连续短按两次；第二次发生在第一次 `BodyTapAck` 尚未结束时。`LifeLabUITests.testRepeatedProductionBodyTapsRestartAndRecover` 两次定向运行均通过，逐次观测到 `Body touched`，最终观测到 `Animated, tail motion complete`。这验证触摸路由、旧反应取消和新反应完成，但无障碍状态本身不证明脸部材质变化。

[正常速度手机录像](body-touch-repeat-phone.mp4)保留两次触摸的实际时间间隔。[源帧接触表](body-touch-repeat-strip.jpg)对应原始录像帧 320、360、400、440、480、520、560：第一次睁眼→闭眼→睁眼，第二次闭眼保持后再次睁眼；头部重新转向，脸与身体材质未错位。测试截图捕获较慢，不能用两张睁眼截图代替连续录像。**正面模拟器的连续轻点与恢复通过；侧面、三分之四以及真机触点仍未验收。**

复现：`WILDBOUND_ONLY_TESTING=WildboundUITests/LifeLabUITests/testRepeatedProductionBodyTapsRestartAndRecover ./script/test.sh`。录制时以 `xcrun simctl io booted recordVideo` 覆盖测试过程，再用 `script/audit-phone-motion-video.py` 按源帧索引取触摸前、第一次表情、间隔、第二次表情和恢复；不要根据 MP4 的平均帧率推算触摸窗口。
