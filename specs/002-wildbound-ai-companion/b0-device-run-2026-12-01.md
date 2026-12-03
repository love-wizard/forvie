# B0 真机验收：2026-12-01 待执行

依据：[B0 真机验收记录表](b0-device-acceptance.md)。本记录只写已核实的构建与设备状态；未在手机上执行的项目均记为未测。

| 项目 | 当前证据与状态 |
|---|---|
| 2026-12-01 试玩包 | 当时的 `./script/build-playtest.sh` 生成 `/tmp/wildbound-playtest-build/Build/Products/Debug-iphoneos/WildboundApp.app`；bundle ID `com.wildbound.lifelab.playtest`；版本 `1.0`；2026-12-01 13:27 CST 按 13:09 角色源码重建成功，包含中文/英文点击短台词、摸头回应、本地手动停止计数与双语虚构冒险目录；包内 `AdventureBehavior.json` 与共享目录逐字节一致。当前脚本已改用 Release，旧路径仅作历史记录 |
| 签名 | `codesign --verify --deep --strict` 通过；Apple Development: Zhong Yunxiao；Team `3WZ3M92KDJ` |
| 包内能力 | 签名仅含 application identifier、team identifier、`get-task-allow`；不含 HealthKit、App Group、Sign in with Apple；`WildboundHealthImportEnabled=false`，日记明确提示本包不可导入 Apple Health。可测触摸、离线日记、语音与本地记忆，不能据此验收健康导入、Widget 共享或真实 Apple 登录 |
| 完整功能工程签名 | `project.yml` 已为主 App 与 Widget 固定现有签名团队 `3WZ3M92KDJ` 并启用自动签名。14:37 在独立 `b93d700` 检出目录用 `-allowProvisioningUpdates` 复建仍失败：Xcode 报 `No Accounts`；现有通用描述文件不含 App Groups、HealthKit、Sign in with Apple，且不支持 `group.com.wildbound.lifelab`。需在 Xcode 登录开发者账户并取得对应能力描述文件后重建；试玩包可独立运行，但不具备这些能力 |
| 目标设备 | iPhone 14 Pro Max，2026-12-01 14:18 CoreDevice 变为 `available (paired)`，有线连接，开发者模式已启用；13:27 试玩包已安装为 `com.wildbound.lifelab.playtest`。首次启动被 iOS 以签名/开发者信任错误拒绝；14:21 再次启动成功，CoreDevice 进程列表确认 `WildboundApp` PID 21694 正在运行。本地签名校验、描述文件有效期、Team、bundle ID 与手机 UDID 均匹配。用户随后在试玩包轻点宠物并使用“冒险日记 → Hear companion voice”，确认能听到短台词，暂未发现问题；其他操作仍待观察 |
| 自动化基线 | 锁定依赖重装后，服务端集成 **84/84**、完整 Python **272/272** 通过；恢复任务文档后的冒险/文档契约定向 **17/17** 通过。13:13 隔离模拟器完整 iOS 回归 **168/168**；仓库 `./script/test.sh` 独立复验结果包 `Test-Wildbound-2026.12.01_13-28-16-+0800.xcresult` 亦为 **168/168**，脚本退出码 0。模拟器结果不替代下述真机项目 |
| 桌面试玩 | 独立 `Wildbound Playtest iPhone`（iOS 26.5，UDID `DFFC0B9D-73E1-480C-B05A-948273273881`）已安装并启动 Release 模拟器包 `com.wildbound.lifelab`；07:31 截图 `/tmp/wildbound-playtest-release.png` 确认宠物主界面正常显示且无美术调试按钮。此构建未签正式 entitlement，不能替代手机授权/性能/语音听感验收 |
| 2026-12-01 下一版试玩包 | 17:24 CST 从干净的 `b6ff4e1` 检出重建到当时的 `/tmp/wildbound-playtest-build/Build/Products/Debug-iphoneos/WildboundApp.app`，含本地访问历史开启时的首次记录修复；bundle ID `com.wildbound.lifelab.playtest`，`codesign --verify --deep --strict` 通过，`WildboundHealthImportEnabled=false`，主可执行文件 SHA-256 `b07aac19b854d4a887414539a9d877c8911ab378c0d1719c5edcb47d3afb6b4e`。这版尚未安装到手机；构建时 Xcode 报设备被密码锁住，且用户的手动随行试用可能正在进行 |

## 真机执行状态

| 检查项 | 状态 | 证据/备注 |
|---|---|---|
| 首启、宠物身份与离线手动活动 | 部分 | 安装和启动成功，进程在手机运行；首屏呈现、身份一致性和手动活动仍待实际操作 |
| 点击短台词、停止、静音及来电/后台中断 | 部分 | 用户确认轻点宠物和“冒险日记 → Hear companion voice”均能听到短台词，暂未发现问题；停止、静音、蓝牙、来电及后台中断未测 |
| 活动来源、记忆确认/编辑/删除及重启 | 未测 | 记录同一宠物 ID |
| 随行至少 15 分钟、重复结算与第二次独立活动 | 未测 | 不把模拟器测试当成真实携宠活动 |
| 删除旧宠物后不恢复，新宠物另起 cohort | 未测 | 留到其他回访检查之后 |
| HealthKit 拒权、主动导入与归并 | 未测 | 需带 HealthKit entitlement 的正式包 |
| Widget 共享容器、桌面刷新与点击 | 未测 | 需带 App Group entitlement 的正式包 |
| D1/D7 与再次携宠活动基线 | 未测 | 需真实用户研究记录 |

**当前范围（用户 2026-12-01 选择）**：暂时只用试玩包。先验证触摸、离线手动活动、点击短台词、静音/停止和本地记忆；记录实际听感、误触、重启恢复与随行计时。HealthKit、Widget 共享和 Apple 登录仍需正式能力签名，暂缓真机验收，不能由试玩结果推断通过。

## 2026-12-02 续记

从 CI 全绿的 `bad8b40a4675a7096e4f6f7b79cf4473915d9afe` 干净工作区运行 `./script/build-playtest.sh`，在忽略目录 `artifacts/playtest/bad8b40/WildboundApp.app` 保留安装包和 `manifest.txt`。bundle ID 为 `com.wildbound.lifelab.playtest`，Team ID 为 `3WZ3M92KDJ`，可执行文件 SHA-256 为 `16e34a6d7a4315fb263156f6496b8c3a3d39cc8519a0719db540c395ea160f70`；`codesign --verify --deep --strict` 通过，脚本确认未带 HealthKit、App Group 或 Apple 登录 entitlement。该本机包未上传远程仓库；`xcrun devicectl list devices` 中 iPhone 14 Pro Max 为 `unavailable`，故新版未安装，上一版手机试玩反馈也不能据此升级为新版真机验收。

## 2026-12-03 续记

从 `bf7ab628b563355296c397ad84d05365792e78a6` 干净工作区运行当时的 `./script/build-playtest.sh`，该版安装包保留在本机忽略目录 `artifacts/playtest/bf7ab62/WildboundApp.app`，构建信息见同目录 `manifest.txt`。bundle ID 仍为 `com.wildbound.lifelab.playtest`，Team ID 为 `3WZ3M92KDJ`，可执行文件 SHA-256 为 `2f42284a1adf5b1c33705e295946423b28449cdcab396c5d5ce0dd232d2bcec9`；复制后 `codesign --verify --deep --strict` 通过。试玩包脚本确认 `WildboundHealthImportEnabled=false` 且不含 HealthKit、App Group 或 Apple 登录 entitlement；不能用于这三项验收。

同提交本机 iOS 完整套件 **177/177**、已跟踪 Python 测试 **294/294**、Python 集成 **84/84** 通过；GitHub 主线 iOS [`47009462424`](https://github.com/love-wizard/forvie/actions/runs/47009462424)、Backend [`47009462419`](https://github.com/love-wizard/forvie/actions/runs/47009462419)、Godot [`47009462399`](https://github.com/love-wizard/forvie/actions/runs/47009462399) 均通过。`xcrun devicectl list devices` 仍显示 iPhone 14 Pro Max 为 `unavailable`，本包尚未安装，故上表真机项目状态不变；先前用户对旧试玩包短台词的试听反馈不代表本包已验收。

### Release 试玩包外观核验

`57e7673` 将 `./script/build-playtest.sh` 改为 Release 配置，输出 `Release-iphoneos/WildboundApp.app`，不再把 `#if DEBUG` 的美术预览按钮交给试玩用户。签名设备包保留于本机忽略目录 `artifacts/playtest/57e7673/WildboundApp.app`；`manifest.txt` 记录 Team、bundle ID、SHA-256 和构建配置，复制后的 `codesign --verify --deep --strict` 通过，健康导入仍关闭，签名不含 HealthKit、App Group 或 Apple 登录 entitlement。独立 iPhone 17、iOS 26.5 模拟器安装并启动同配置 Release 包，`artifacts/playtest/57e7673/home.png` 显示宠物、日记和设置入口，主屏无美术调试按钮。新脚本回归测试 **1/1**、Python 集成 **84/84**、本机标准 `./script/test.sh` **177/177** 通过，结果包 `Test-Wildbound-2026.12.03_09-51-18-+0800.xcresult`。此截图与模拟器测试不替代语音、触摸或真机性能验收；iPhone 14 Pro Max 仍为 `unavailable`，设备包未安装。

### `051a006` Release 模拟器续验

从远程 `main` 的 `051a0062c56e51a96a5684aff975ed2a8f15c6b4` 重建受限 Release 设备包，保留在忽略目录 `artifacts/playtest/051a006/WildboundApp.app`。可执行文件 SHA-256 为 `f596904ff74cd2b33bdee1313c4d325c6d83b50fc9c4a83026df05ae8c9eff89`；复制后严格验签通过，健康导入关闭，签名仍只有试玩用 Team、bundle ID 与开发调试授权。用户确认手机暂未连接，先继续模拟器验证。

同源码的 Release 模拟器包在独立 iPhone 17 / iOS 26.5 模拟器成功安装启动，`artifacts/playtest/051a006/home.png` 显示宠物、日记、设置入口且没有美术调试按钮。Release 配置 XCTest（仅测试构建开启 Swift 可测试性）覆盖手动冒险与语音播放/停止按钮、随行取消、访问历史开关、记忆编辑及摸头反应。首批四项中 **3/4** 通过；记忆编辑项读到前一项已保存的同一故事，因为 Release 构建不会启用调试版的测试数据目录。卸载测试 App 清空数据后，记忆编辑单项 **1/1** 通过；摸头反应单项 **1/1** 通过。结果包分别为 `Test-Wildbound-2026.12.03_11-19-32-+0800.xcresult`、`Test-Wildbound-2026.12.03_11-23-59-+0800.xcresult`、`Test-Wildbound-2026.12.03_11-25-08-+0800.xcresult`。这些用例只证明模拟器上的 UI 行为，不证明扬声器听感、实机后台中断、户外误触或电量。

继续按每项单独卸载测试 App 的方式执行 Release 模拟器 UI 用例：删除故事记忆后重启仍无法检索原记忆 **1/1** 通过（`Test-Wildbound-2026.12.03_14-58-34-+0800.xcresult`）；删除整个宠物后重启保持删除状态、主动创建后才恢复宠物 **1/1** 通过（`Test-Wildbound-2026.12.03_15-00-00-+0800.xcresult`）。这进一步覆盖本地删除路径，不等于云端索引清理或真机备份/恢复验收。

独立清空测试数据后，Release 模拟器又通过人格语气重启持久化及重置 **1/1**（`Test-Wildbound-2026.12.03_15-05-01-+0800.xcresult`）、主动程度默认安静及重启持久化 **1/1**（`Test-Wildbound-2026.12.03_15-05-57-+0800.xcresult`）、手动活动记忆需确认且保留“用户报告”来源 **1/1**（`Test-Wildbound-2026.12.03_15-09-05-+0800.xcresult`）。这些是单设备模拟器路径，不证明跨设备同步或真实用户感受。
