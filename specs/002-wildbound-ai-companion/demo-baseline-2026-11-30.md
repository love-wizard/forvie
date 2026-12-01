# 现有 iPhone demo 复用评估（2026-11-30）

**结论**：`apps/ios/WildboundApp` 是后续客户端研发基线。沿用其 SwiftUI + RealityKit 应用、已获认可的森灵资产和交互测试；B0 数据与权限能力在同一 App 内增量建设。不要以旧 Godot/SceneKit 样片或新的空工程替换它。

## 已核对的事实

| 方面 | 仓库现状 | 对后续研发的含义 |
|---|---|---|
| App 入口 | `WildboundApp.swift` 直接打开 `LifeLabView`；`project.yml` 有应用、单元和 UI 测试 target，最低 iOS 17 | 保留启动链路与构建脚本，后续页面/数据层渐进接入 |
| 角色呈现 | `LifeLabView` 嵌入 `RealityPetView`，后者在 RealityKit 加载 `Assets/ForestSpirit.usdz` | 以现有角色视图为显示组件；不要让模型或网络响应驱动骨骼实时动作 |
| 已获认可的资产 | App 内 USDZ 与 `trellis2-forest-spirit-mobile-nearest-color-v2.usdz` SHA-256 相同：`71f92ab227d36275bba1c8c1632ee03932a3397e4505f4cf3c5701273513dee8` | 保持该外观基线，角色线程中的未通过候选不覆盖 App 资产 |
| 交互 | `InteractionStateMachine.swift`、RealityKit 控制器、声音/触觉设置；摸头、拎起、摇尾、点头/摇头等有模拟器测试 | B0 的主动行为须服从触摸抢占与 Reduce Motion；复用现有状态机，避免两套并行控制 |
| 测试 | `WildboundTests` 和 `WildboundUITests` 覆盖基础状态转换、加载、动作及设置持久化；近期 `./script/test.sh` 退出 0 | 新功能继续用同一 Xcode scheme 和 CI，增补数据、权限及离线测试 |
| 数据与服务 | 当前只用 `UserDefaults` 保存声音/触觉开关；没有 HealthKit、Widget、账户、网络客户端或服务端工程 | B0 需要新的本地持久化/事件契约；服务端应从最小契约与授权边界起步，不能假设已有 API |

## 尚未通过的验收

角色制作线程最新记录仍保留当前模拟器资产。新的眼睑、鼻口和颧部表情候选未通过视觉验收；自然卧下/睡眠、四足关节形变、真机触觉/帧率与 100 个 DNA 个体也未完成。模拟器测试通过只证明工程和部分动作可运行，不代表 `001` 的 A 阶段已经通过。

## 研发切入点

1. **立即可做，不改角色外观**：冻结 `ActivityEvent`、`LifeContext` 和权限/来源契约；在现有 iOS 工程中设计本地 `PetRepository`、事件去重和可迁移存储；为 B0 做规则回顾的纯数据层与测试。服务端并行完成最小事件契约和健康数据用途决策。
2. **角色线程继续负责**：修眼部、表情、自然动作，并做真实 iPhone 的触觉、10 分钟性能和 100 个体验收。未通过候选不进入 App 的默认 USDZ。
3. **集成闸门**：只有 A 阶段通过后，才把 B0 的孵化、活动滋养、Widget 和规则回顾作为正式 7 天体验给用户验证；B1 的云端人格/记忆仍须 B0 基线支持。

客户端实现时把新领域状态与 `RealityPetController` 分开：角色控制器只接受经过策略筛选的显示意图，本地仓储保存宠物/活动/记忆，视图负责呈现。这样可以继续复用已认可的角色，同时避免将成长规则和模型调用塞入约 29 KB 的角色视图文件。`Creature3DView.swift` 是旧 SceneKit 对照，不是当前入口。
