# Wildbound

当前阶段：按[三阶段角色验证计划](specs/001-wildbound-life-lab/three-stage-production-2026-11-26.md)先完成**一只真实 3D 角色资产**，再用 SwiftUI + RealityKit 做 iPhone 生命感 POC，最后基于同一模型验证 100 个 DNA 个体。造型以最新的[角色设计圣经 v1.0](art/forest01/wildbound-forest-spirit-design-bible-v1.png)为准。Godot、SceneKit、2D 与写实赤狐换色实验保留作历史基线，均未通过当前角色验收。

- [项目约定](.specify/memory/constitution.md)
- [首个 demo 功能规格](specs/001-wildbound-life-lab/spec.md)
- [角色与首屏设计](specs/001-wildbound-life-lab/design.md)
- [Forest 01 主视觉与角色资产记录](art/forest01/README.md)
- [角色设计圣经 v1.0](art/forest01/wildbound-forest-spirit-design-bible-v1.png)
- [三阶段计划与 3D 技术对照](specs/001-wildbound-life-lab/three-stage-production-2026-11-26.md)
- [2D 首个样片范围与状态](specs/001-wildbound-life-lab/2d-pilot.md)
- [实施计划](specs/001-wildbound-life-lab/plan.md)
- [任务清单](specs/001-wildbound-life-lab/tasks.md)
- [决策与假设](specs/001-wildbound-life-lab/research.md)
- [角色引擎选型](specs/001-wildbound-life-lab/engine-decision.md)
- [竞品技术核查](specs/001-wildbound-life-lab/competitor-tech-review.md)
- [开发入口](specs/001-wildbound-life-lab/quickstart.md)
- [最新原始资料](docs/reference/README.md)：产品设计 V1.1、商业策划 V1.7
- [AI 商业策划修订 V1.8](docs/Wildbound_Business_Plan_V1.8_AI_CN.md) · [AI 产品设计修订 V1.2](docs/Wildbound_Product_Design_V1.2_AI_CN.md)：长期方向与阶段验证，不改变当前 Life Lab 交付范围
- [后续 AI 户外伙伴 Spec Kit](specs/002-wildbound-ai-companion/spec.md)：[实施计划](specs/002-wildbound-ai-companion/plan.md) · [客户端/服务端任务](specs/002-wildbound-ai-companion/tasks.md)
- [现有 iPhone demo 复用评估](specs/002-wildbound-ai-companion/demo-baseline-2026-11-30.md)：继续沿用已认可森灵与 RealityKit 工程，B0 数据层可并行准备
- [B0 本地数据契约](specs/002-wildbound-ai-companion/contracts.md)：已在 iOS demo 开始实现稳定身份、事件去重和本地快照；见 002 任务清单 T001/T010
- B0 活动日记已支持无权限手动记录与用户主动导入 Apple Health 运动摘要；只在本机保存，当前真机授权和 App Review 用途验证见 [002 决策记录](specs/002-wildbound-ai-companion/research.md)

## 运行

Godot demo 的打开方式见 [Godot 工程说明](apps/godot/README.md)，运行检查：`./script/test-godot.sh`。原生基线需要 Xcode 26 与 XcodeGen：在 `apps/ios` 执行 `xcodegen generate`，打开生成的 `Wildbound.xcodeproj`，选择 `Wildbound` scheme 和 iPhone 模拟器运行。运行原生单元与界面测试：`./script/test.sh`。

Godot 默认运行 2D 森林伙伴样片。旧 3D 骨骼狐狸模型仍保留在独立场景作对照，来源和许可见 [资产说明](apps/godot/WildboundLifeLab/assets/README.md)。2D 样片目前能眨眼、点按触发舔毛姿势序列；动作过渡仍需打磨。

iPhone demo 当前使用[14,958 面的 Forest Spirit](art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v2.usdz)；[独立 Blender 工程](art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v2.blend)包含同一模型、材质、31 骨、待机与呼吸动作。可查看[模拟器画面](artifacts/forest-spirit-mobile-nearest-color-simulator-v2.png)。摸头、拎起、旋转与摇尾的模拟器测试通过；真实眨眼、睡眠、自然关节形变和真机 60 fps 仍待完成。

[查看主视觉设定板](art/forest01/wildbound-companion-concept-board.png) · [查看 2D 场景](art/forest01/forest-spirit-2d-scene-review.png) · [查看舔毛评审短片](art/forest01/forest-spirit-2d-groom-review.mp4)
