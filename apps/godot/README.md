# Wildbound Life Lab · Godot 2D 样片

首个可交互视觉与手感 demo 位于 `WildboundLifeLab/`。用 Godot 4.7.2 导入其中的 `project.godot`，点击运行即可。也可在 macOS 终端执行：

```sh
/Applications/Godot.app/Contents/MacOS/Godot --path apps/godot/WildboundLifeLab
```

默认入口已恢复为 `res://scenes/forest01_2d_lab.tscn`，仅保留作早期交互基线；它的整图换姿势动作不符合自然宠物的目标。[旧场景截图](../../art/forest01/forest-spirit-2d-scene-review.png)。

分层切片实验位于 `res://scenes/forest01_rig_experiment.tscn`，有连续呼吸、点头、摇头、舔胸毛和轻跳，但四肢接缝、关节姿态与落地重量感不成立，已撤回默认入口。[失败评审画面](../../art/forest01/forest-spirit-2d-rig-default-review.png)。下一步按[角色技术调研](../../specs/001-wildbound-life-lab/character-tech-research-2026-11-26.md)重做完整 3D 角色资产与动画。

旧 3D 技术对照可显式运行 `res://scenes/life_lab.tscn`；它包含骨骼狐狸、拖动旋转和回正实验，但造型与动画不作为当前角色品质基准。

运行 `./script/test-godot.sh` 检查脚本加载、状态机和场景启动。当前只覆盖 POC 的一部分交互；产品设计 V1.1 的 8 个动作、100 个可辨个体、局部形变与真机性能闸门仍待实现和验收。

2D 角色范围与剩余工作见[样片说明](../../specs/001-wildbound-life-lab/2d-pilot.md)。
