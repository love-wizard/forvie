# Wildbound Life Lab · Unity

Unity 6 对比工程路径：`WildboundLifeLab/`。当前可运行手感样片已转到 `apps/godot/WildboundLifeLab/`；本目录保留先前的 Unity 实现，用于后续引擎对照，不作为当前运行入口。

## 打开

1. 用 Unity Hub 安装与 `ProjectSettings/ProjectVersion.txt` 对应的 Editor，并打开 `WildboundLifeLab/`。
2. 在 Editor 菜单选择 **Wildbound → Create Life Lab Scene**。该命令生成 `Assets/Scenes/LifeLab.unity` 并加入构建场景。
3. 点击 Play。鼠标或触摸可抚摸、长按拎起并拖放。右上角可开关声音和触觉。

场景使用代码生成的原创 3D 占位角色、环境、灯光与短音效；没有外部资产依赖。iOS 触觉桥接位于 `Assets/Plugins/iOS/WildboundHaptics.mm`。正式角色模型、材质与骨骼动画仍需制作，当前画面仅用于交互技术验证。

EditMode 测试在 Unity Test Runner 中运行 `Wildbound.EditMode.Tests`。
命令行可从仓库根目录运行 `./script/test-unity.sh`，自动生成场景并执行 EditMode 测试。
