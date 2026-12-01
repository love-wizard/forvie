# B0 本地数据契约 v1

**状态**：T001 第一版；本地数据层已接入，服务端 v1 HTTP 原型尚未部署。字段名采用 `snake_case`，时间为 UTC ISO 8601，ID 为 UUID 字符串。所有跨设备/云端传输还须经过独立授权与用途审查。

## 类型与不可变约束

| 类型 | 必要字段 | 约束 |
|---|---|---|
| `PetIdentity` | `pet_id`, `species`, `asset_version`, `identity_origin` | `pet_id` 创建后不变；当前 demo 的 `identity_origin=demo`，不能冒充已孵化 DNA；正式孵化再写 `genome_version`、`appearance_signature` |
| `PetPersona` | `pet_id`, `persona_version`, `tone_preference`, `initiative_preference` | 与现有宠物身份绑定；语气与主动性均默认 `quiet`、版本 1，修改任一偏好时版本递增，不改变身份、DNA、奖励或既有记忆。主动性可选 `quiet`/`occasional`/`lively`；旧快照缺少此字段时按 `quiet` 读取，缺少整个可选对象时按同一 `pet_id` 补齐默认值；不匹配的 `pet_id` 或无效版本为损坏数据 |
| `ActivityEvent` | `event_id`, `pet_id`, `source_type`, `activity_type`, `started_at`, `ended_at`, `dedup_key`, `consent_version` | `source_type` 为 `verified_activity` 或 `user_report`；`dedup_key` 在同一宠物下唯一；可选 `linked_to_event_id` 指向同一活动最早保存的事件，不改变两条记录各自来源；可选 `accompanied_session_id` 仅由用户明确开始和结束随行的本地流程写入，仍是用户自述，不证明地理位置；只记录规范化活动，不默认保存原始健康记录或精确轨迹 |
| `AccompaniedOuting` | `session_id`, `pet_id`, `activity_type`, `started_at` | `PetSnapshot.active_outing` 可选且同一时刻最多一个；仅用户点击开始时创建。结束须在 15 分钟至 24 小时内，生成同 ID 的 `ActivityEvent` 并在同一原子快照中清除会话；取消不生成活动或成长。旧快照缺字段视为无进行中的随行 |
| `GrowthEvent` | `event_id`, `pet_id`, `source_activity_id`, `rule_version`, `metric`, `amount` | 必须引用已存活动；同一活动、规则版本与指标只结算一次；数值和规则版本由确定性引擎生成，模型无写权限 |
| `BasicMemory` | `memory_id`, `pet_id`, `source_type`, `source_ref`, `content`, `consent_version`, `created_at` | 来源为 `verified_activity`、`user_report` 或 `fictional_event`；`source_ref` 必须指向同一宠物已保存的活动，事实/自述来源还须与活动来源一致。用户查看来源和摘要后明确确认才保存活动记忆；虚构故事由用户明确保存。编辑保留原来源与 ID，增加可选 `edited_at` 并在界面标明用户改写，限制 1–160 字符，旧文本不能从恢复备份复现；编辑后的虚构故事不能被规则引擎误当未修改的原始线索。云端同步时不能把用户改写的健康摘要冒充原始 HealthKit 事实。云端同步与授权仍属 B1 |
| `WidgetSnapshot` | `pet_id`, `asset_version`, `pose_id`, `state_version`, `snapshot_time` | 与 App 同一身份；只在 App Group 保存这五项，`pose_id` 限 `resting`/`curious`；不得含活动原文、记忆、健康或位置数据；超过 24 小时的快照显示需打开 App 核对；不认识的 `asset_version` 使用通用占位图，不能展示错误物种 |
| `ConsentSnapshot` | `health`, `location`, `microphone`, `notifications`, `cloud_memory`, `version` | 每项独立；本地默认拒绝。系统权限状态与用户选择需要再次核对；T011 实施 |

`ActivityEvent.source_type=verified_activity` 只表示已从授权记录读取并完成本地规范化，不是医学或位置真实性证明。手动输入是 `user_report`。`fictional_event` 只能用于故事/记忆，不能伪装成真实活动或触发需要真实活动的奖励。

跨来源归并是 v1 的兼容性可选字段：旧快照缺少 `linked_to_event_id` 时按独立活动读取。新样本与已有样本必须属于同一宠物、同一活动类型，开始和结束时间各相差不超过 10 分钟，且重叠达到较短区间的 80%，才视为同一活动；比较使用绝对时间，不使用当前时区。两条来源记录均保留，后到的记录指向首条；日记与后续实验指标按首条计一次，关联记录不会再次结算羁绊。此规则是保守的 B0 候选，真机样本仍需审查误归并率。

若同一规范活动的任一来源记录带 `accompanied_session_id`，它计作一次**用户主动开启的随行记录**；仍只计一条活动和一次羁绊。手动补录或历史 HealthKit 导入没有该字段，不能单独计作随行。定时开始/结束表示用户意图，不能证明设备始终跟随或用户确实在户外。

## 可解析示例

以下 JSON 是契约示例，不是实际用户数据。未开放的字段用 `null`，不补造出生基因或坐标。

```json
{
  "schema_version": 1,
  "identity": {
    "pet_id": "22222222-2222-4222-8222-222222222222",
    "species": "forest_spirit",
    "asset_version": "forest-spirit-mobile-nearest-color-v2",
    "identity_origin": "demo",
    "genome_version": null,
    "appearance_signature": null
  },
  "persona": {
    "pet_id": "22222222-2222-4222-8222-222222222222",
    "persona_version": 1,
    "tone_preference": "quiet",
    "initiative_preference": "quiet"
  },
  "activity_events": [
    {
      "event_id": "33333333-3333-4333-8333-333333333333",
      "pet_id": "22222222-2222-4222-8222-222222222222",
      "source_type": "user_report",
      "activity_type": "hike",
      "started_at": "2026-11-30T01:00:00Z",
      "ended_at": "2026-11-30T02:00:00Z",
      "dedup_key": "manual:33333333-3333-4333-8333-333333333333",
      "consent_version": 0
    }
  ],
  "growth_events": [],
  "basic_memories": []
}
```

本地快照以 `schema_version` 识别格式；不支持的未来版本必须显式报错，不能静默清空已存在的宠物。写入使用原子替换与上一个有效快照备份。读取损坏主文件时可恢复备份；主文件与备份都损坏时保留文件并报告错误，不重新生成身份。

用户确认删除整只本地宠物时，先写 `companion-deleted.marker`；若该宠物已有服务端接受的归属，再把归属写入 `cloud-connection.json` 的持久待删除队列，然后清除宠物快照及备份、`visit-history.json` 和 Widget 快照。删除中断后下次读取须继续清理，不能从旧备份恢复身份；用户明确选择“开始新宠物”后才移除标记并生成新 `pet_id`。用户也可单独撤回云同步：把当前归属移入同一队列，但不写本地删除标记、不清除本地宠物。队列只存账户 ID、宠物 ID、同步同意版本，不存 Bearer；有有效会话时在前台重试 DELETE，只有收到服务端成功响应（包括已删除）才移除队列项。已删本地宠物但云删除待完成时，配置了服务地址的构建仍提供云端清理入口，可重新登录原 Apple 账户重试；默认无服务地址的构建不显示该入口，但有效旧会话仍可在前台自动重试。撤回后同一宠物重新授权须使用高于前次的同意版本，端侧保留最高版本。状态文件损坏时不能静默越过删除队列。此流程尚未覆盖云备份、研究数据或账户注销；正式产品须保证服务地址迁移后仍能完成既有删除请求。

## 实施边界

- T010 先实现宠物身份、活动、成长事件与基础记忆的持久化容器和幂等性，不引入 HealthKit、奖励公式、云同步或可见产品流程。
- B0 试行规则：用户自述步行、跑步或徒步至少 15 分钟，活动与 `bond +1` 在同一快照原子写入；按提交时设备本地日历每天最多结算一次。用户主动导入的 HealthKit 运动只在运动结束日期仍为导入当天时参与同一上限；历史运动只进入日记，不追溯发放成长。距离和强度不增加收益，休息不扣分。数值是待用户实验校准的游戏参数，不是健康评价；真实生态印记尚未接入。
- 现有 `soundEnabled` / `hapticsEnabled` 仍由 `UserDefaults` 保存；这是已上线 demo 的设置，后续迁移不得重置。`PetPersona` 与宠物快照一起保存，设置页可查看语气与主动性偏好并重置语气；主动消息交付、通知权限和跨设备同步仍属于 T011/T022。
- Widget 扩展只读取 `group.com.wildbound.lifelab/companion-widget.json`，不读取主 App 私有的 `pet-snapshot.json`。主 App 提交身份或可见状态后才请求 WidgetKit 刷新；系统控制实际刷新时间，组件点击使用 `wildbound://companion` 返回主 App。
- 服务端事件契约需在 T016 建立时复核字段、权限与身份绑定；本文件不能替代 API 鉴权或 HealthKit 用途审查。

## T016 HTTP 契约原型（尚未部署）

可选 Apple 账户模块开启时，`POST /v1/auth/apple/challenge` 返回服务端随机 `challenge_id` 与一次性 `nonce`，有效 5 分钟。客户端将 nonce 放进原生 Apple 授权请求；`POST /v1/auth/apple/exchange` 提交 `schema_version=1`、`challenge_id`、`identity_token`。服务端先原子消耗挑战，再验证 Apple 公钥签名、issuer、正式 App ID audience、有效期和 nonce；无效或重放返回 401。成功返回 `account_id`、随机 `bearer_token` 与 `expires_at`，令牌有效 7 天，仓中只保存其 SHA-256 摘要，两个认证响应设置 `Cache-Control: no-store`。此账户会话初始没有宠物范围，不能上传身份或活动。

用户明确同意同步后，`POST /v1/auth/pets/claim` 带 Wildbound Bearer、`schema_version=1`、`pet_id`、`sync_consent_version` 和 `confirmed=true`，首次绑定该账户的宠物；同值重试返回 `claimed=false`，跨账户抢占、同时绑定第二只宠物或不同同意版本返回 409。当前同一时刻只允许一个活动宠物范围。云删除后旧宠的范围变为只可重试删除的墓碑，旧会话不能重新上传；同一账户可确认绑定一只新宠，重新绑定旧宠须递增同意版本。仍未实现会话续期或账户注销。宠物首次归属仍以本地随机 UUID 的持有为基础，尚无独立的宠物恢复密钥证明；正式产品需在跨设备恢复流程中补齐。B0 客户端不调用这些接口，Apple capability、真实身份令牌及生产部署仍未验收。

`POST /v1/identities` 接受 `schema_version=1`、`pet_id`、`species=forest_spirit`、`asset_version`、`identity_origin` 和正数 `sync_consent_version`。`POST /v1/activities` 接受 `schema_version=1`、`event_id`、`pet_id`、`source_type=user_report`、`activity_type`、带时区的开始/结束时间、`dedup_key` 和正数 `consent_version`。活动时长须在 15 分钟至 24 小时内。响应为 `created` 与 `object_id`；同一身份或事件的相同重试返回 `created=false`，同 ID/去重键但内容不同返回 409。

两个接口都要求 Bearer 令牌经**服务端注入的验证器**解析为账户、允许的宠物 ID 和当前同步同意版本；无效令牌返回 401，越权或版本不符返回 403。未知字段返回 422，因此心率、路线、原始健康记录不会进入此原型。客户端自称 `verified_activity` 的活动暂时拒绝，待可信活动来源方案完成后另定契约。测试验证器仅是夹具；Apple 登录与客户端确认上传已有原型，仍无生产部署或跨设备宠物归属证明。

`DELETE /v1/pets/{pet_id}/activities/{event_id}` 在账户及活动宠物范围验证后幂等删除一条已上传的自述活动，响应为 `deleted` 与 `pet_id`。服务端保留该活动 ID 的同意版本墓碑，拒绝同版本迟到的 POST；整宠云删除会清理墓碑。客户端每次确认分享记忆都为其来源活动分配新的云端活动 ID 与去重键，删除或撤回记忆时先清除云记忆，再清除这条专属云活动；本地活动 ID 不变。旧试验版在专属云活动 ID 引入前分享的记录无法仅凭本地状态定位对应活动，需使用整宠云删除清理。

`DELETE /v1/sync/pets/{pet_id}` 在账户与宠物范围验证后删除该账户在云端原型中的宠物身份和规范活动；若已接入记忆仓，先撤回并删除该宠物的云端短记忆。即使同步同意已撤回，也可执行清理。使用 Apple 账户仓时，此操作还停用上传范围、保留只用于重复删除的归属墓碑。响应为 `deleted` 与 `pet_id`，重复删除返回 `deleted=false`。本接口未清除未来可能增加的备份或队列，因此不能代替完整账户数据删除流程。

记忆原型在注入 `SQLiteMemoryStore` 后才开放：`POST/DELETE /v1/pets/{pet_id}/memory-consent` 负责显式同意及撤回，重新同意须提高 `consent_version`；`POST/GET /v1/pets/{pet_id}/memories`、`GET .../export`、`PATCH/DELETE .../{memory_id}` 负责保存、读取、导出、编辑和删除。写入包含 `schema_version=1`、`memory_id`、`pet_id`、`source_type`、`source_ref`、1–160 字符的 `content`、正数授权版本及 `user_confirmed=true`；服务端去除内容首尾空白并拒绝纯空白，`source_ref` 必须指向该账户、该宠物已保存的用户自述活动。编辑响应为 `changed` 与 `memory_id`，删除响应为 `deleted` 与 `pet_id`。当前不接受 `verified_activity` 云端记忆。旧 POC 记录若缺来源引用，迁移时删除，不能进入模型上下文。所有内容操作核对服务端持久化授权；撤权后读取/写入拒绝，删除仍可执行。

`PUT /v1/pets/{pet_id}/persona` 接受 `schema_version=1`、`pet_id`、正数 `persona_version` 和 `tone_preference=quiet|curious|warm`；服务端核对账户、宠物归属和同步授权版本，同版同值重试返回 `changed=false`，更改时版本须递增，旧决策缓存随之失效。注入额度网关后，`POST /v1/pets/{pet_id}/intent` 接受 `schema_version=1`、已保存的 `event_id`、当前 `persona_version`、`policy_version=1` 与当前记忆 `consent_version`；响应只含 `PolicyDecision`。服务端按已鉴权账户和宠物读取已存人格、该用户自述活动及最多三条当前授权记忆，拒绝旧人格版本、未结束活动、撤权、未知来源和请求中额外夹带的活动/记忆内容。已存语气偏好进入最小模型上下文；模型不得读取客户端直接拼装的 `LifeContext`。安全上下文只覆盖已完成的步行/跑步/徒步回顾，因此该接口仍是未部署原型，客户端执行前仍须核对本地人格版本与当前中断/风险状态。

iOS `CompanionCloudClient` 与上述 v1 路径对齐：调用方须显式提供 HTTPS 地址、账户令牌、同步及记忆授权版本；仅 `user_report` 活动可上传，记忆上传须由用户再次确认并引用同宠物已保存的自述活动。客户端不发送 `ActivityEvent` 的本地关联、虚构奇遇或健康原始字段。记忆列表与 JSON 导出请求用 GET 查询参数传当前 `consent_version`，无正文；列表解码为类型化的 `CloudMemorySnippet`。记忆上传和编辑会先去除首尾空白，拒绝纯空白及超过 160 个 Unicode 标量的内容；编辑使用当前授权版本，正文只含 `schema_version`、`content` 与 `consent_version`。单条记忆与其专属云活动删除、撤回记忆同意与删除宠物云端副本使用独立的 `CompanionCloudDeletionAccess`，只要求经服务端验证的账户令牌，不要求仍持有正数同意版本。DELETE 请求无正文；编辑和删除响应须分别匹配记忆 ID、宠物 ID。身份与人格上传响应还须匹配提交的宠物 ID 和人格版本。离线整宠删除的本地队列已实现。`cloud-memory-state.json` 在来源活动与记忆两次 POST 之前留下可恢复的成对删除记录；上传回执后只有同一份本地记忆仍存在且未编辑，才转为已上传。已上传记忆的本地编辑/删除先排队两条云 DELETE，断网时保留；整宠云 DELETE 确认后再清理这些单条状态。配置 HTTPS 服务地址并完成账户和宠物绑定后，记忆授权须另经用户确认；日记每条记忆又需单独确认，先以新的云 ID 上传其用户自述来源活动，再以另一云 ID 上传短记忆。撤回记忆授权会持久排队云端记忆与专属活动 DELETE，本地记录不受影响。服务端对单条删除写入按同意版本隔离的记忆 ID 墓碑，防止延迟上传在同版复活；更高版本重新同意后可重新使用 ID。真实账户、真机和服务端端到端验收仍待完成。

iOS `CompanionAppleAuthClient` 对齐账户端点：要求构建时用 `WILDBOUND_CLOUD_BASE_URL` 预配置 HTTPS 服务地址，默认空值时设置页不显示入口。用户点“Prepare Apple sign-in”后才取一次性 challenge；原生 Apple 授权返回的身份令牌与 challenge ID 兑换为 Wildbound Bearer。登录后仍须在单独确认框中确认保存宠物身份与人格，才发宠物绑定和上传请求；该流程不上传活动、记忆或 HealthKit 数据。Apple 身份令牌只在一次请求的内存中使用，不进入偏好设置；Wildbound 会话由 `CompanionAccountKeychain` 以 `WhenUnlockedThisDeviceOnly` 保存，过期后本地读取即丢弃。正式工程已声明 Sign in with Apple entitlement，但当前无开发账户/对应描述文件和可用服务地址，真实 Apple 弹窗、Keychain 系统调用和服务端联通尚未在真机验证。
