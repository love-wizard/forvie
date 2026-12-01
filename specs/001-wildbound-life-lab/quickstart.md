# Life Lab 开发入口

> 当前执行方向见[三阶段计划](three-stage-production-2026-11-26.md)。本页的 Godot/iOS 运行方法用于历史基线和回归测试。

仓库已有 Godot 3D 交互占位样片、原生 3D 基线和 Unity 对比工程。实施者先读 `.specify/memory/constitution.md`，再读本目录的 `spec.md`、`design.md`、`engine-decision.md`、`plan.md`、`tasks.md`。

## 工程结构

```text
apps/godot/WildboundLifeLab/ 当前可运行的 Godot 3D 占位样片
apps/unity/WildboundLifeLab/ Unity 对比工程
apps/ios/WildboundApp/       SwiftUI 原生基线；后续系统页面
apps/ios/WildboundTests/     原生状态机与设置测试
specs/001-wildbound-life-lab/ 本规格与验收记录
```

Godot 工程的打开与测试见 `apps/godot/README.md`。原生基线的 Xcode scheme 为 `Wildbound`，最低系统版本 iOS 17；运行 `./script/test.sh` 可执行原生单元与界面测试。A 阶段应按产品设计 V1.1 扩至 8 动作、100 个体，再决定量产引擎。

## 交付检查

1. 在真实 iPhone 上打开 App 即可看到森灵，不需登录或授权。
2. 抚摸、抓取、放下可重复操作；取消手势或切后台后角色能恢复。
3. 正式 demo 有原创角色、声音和触觉开关，并可离线运行。
4. 单元测试、真机验收和性能记录可供复查。
