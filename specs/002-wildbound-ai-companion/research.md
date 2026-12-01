# 002 数据与平台决策记录

**日期**：2026-11-30　**范围**：T003 设计决策。实现是否可上架仍需真机与 App Review 验证。

## B0：端侧优先

| 问题 | 当前决策 | 复查条件 |
|---|---|---|
| 云端是否必要 | B0 手动与 HealthKit 活动日记、基础羁绊、规则故事均在 iPhone 完成；无账户或服务端依赖 | B1 需要用户主动选择的跨设备记忆同步时，再建立最小服务 |
| 身份与恢复 | 当前 demo `pet_id` 本地持久化并备份；不把固定美术 demo 当正式孵化 DNA | 正式孵化与 100 DNA 资产闸门通过后设计迁移；不得重置现有宠物 |
| 健康数据用途 | 仅在用户点“Import recent workouts”时请求只读 workout；本地把步行、跑步、徒步摘要映射为活动日记，不上传 HealthKit 原始数据、路线、心率或精确位置 | 上架前核对 Apple 的用途/营销要求、真机授权、有限读取范围与隐私披露 |
| 其他权限 | B0 不请求定位、麦克风、通知或云端记忆权限；这些能力进入相应阶段时逐项解释和单独请求 | B1/B2 的语音、通知、位置或同步功能真正出现前 |
| 第三方模型 | B0 不向模型发送 HealthKit 数据或运动摘要 | B1 如果引入，须先单独决定用户授权、最小数据、删除及供应商用途 |

## Apple 文档约束与实现解释

- [HealthKit 授权文档](https://developer.apple.com/documentation/healthkit/authorizing-access-to-health-data)要求先添加 capability 和读取用途说明；应用无法通过授权结果判断用户是否授予读取权限。故 UI 只说“没有新的可读取运动记录”，不声称“已授权”或“拒绝授权”。
- [HealthKit 设置说明](https://developer.apple.com/documentation/healthkit/setting-up-healthkit)要求在调用前检查设备可用性。当前 adapter 在用户动作后调用 `isHealthDataAvailable()`，只请求 `HKWorkoutType` 读取，不请求写入。
- [HKSampleQuery 文档](https://developer.apple.com/documentation/healthkit/hksamplequery)支持查询 `HKWorkout` 快照。B0 只处理近 30 天、至少 15 分钟的步行/跑步/徒步；来源标为 `verified_activity` 只表示来自可读取 HealthKit 记录，不证明地点或医学事实。
- [App Review 5.1.3](https://developer.apple.com/app-store/review/guidelines/)对健康/健身数据的使用与披露有限制。Wildbound 的市场定位含游戏元素；是否满足平台对运动/健身用途的要求仍是上架闸门。若不能通过，不影响手动活动与规则伙伴体验。

## 后续服务端边界

B1 服务端只在用户主动选择同步时接收最小 `ActivityEvent` 或确认后的记忆；默认不接收 HealthKit 原始数据、精确轨迹、心率、睡眠、环境音频。授权快照版本和来源随事件传递，撤权后停止新同步并按删除契约清理已存内容。账户/恢复方式需在 B1 设计中验证，B0 不提前绑定用户账号。

### B1 账户候选：Sign in with Apple

当前 iOS 单平台原型先验证原生 Sign in with Apple 的服务端身份边界。`AppleIdentityVerifier` 只接受 Apple 公钥签名的 RS256 身份令牌，检查 issuer、App ID audience、有效期、签发时间、subject 与服务端预先签发的一次性 nonce；`SQLiteAppleLoginChallenges` 在兑换时原子消耗 nonce 并限制有效期。Apple 的[公钥集合](https://appleid.apple.com/auth/keys)当前声明 RSA/RS256；[身份验证文档](https://developer.apple.com/documentation/signinwithapple/verifying-a-user)要求核对签名、nonce、issuer、audience 和过期时间。原型现可在 HTTP 端点上兑换 7 天随机 Wildbound 会话，并要求用户确认后才将一只本地宠物绑定到账户；云删后保留仅可重试删除的归属墓碑，并允许同账户确认新宠。Apple 身份令牌不作为业务 API Bearer。客户端已有配置控制的 Apple 登录和单独身份/人格同步确认界面；仍需正式 App ID 签名的真机验收、宠物恢复密钥、会话续期与账户注销、跨设备恢复及部署。
