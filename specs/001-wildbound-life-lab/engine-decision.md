# 角色引擎决策：完整 3D 角色

## 当前结论

> 本页记录早期 Godot 引擎判断。用户之后确认[角色设计圣经 v1.0](../../art/forest01/wildbound-forest-spirit-design-bible-v1.png)和[三阶段计划](three-stage-production-2026-11-26.md)：阶段一先交 Blender 真实资产，阶段二优先验证 SwiftUI + RealityKit iPhone POC，阶段三验证 100 个 DNA 个体。以下“首个 demo 继续 Godot”的结论已过期，Godot 仅保留作技术基线。

用户要求角色能 360° 旋转、自然地自主回到正面，并否定贴片式 2.5D、占位狐狸的外形和程序拼出的跳跃。当前 `apps/godot/WildboundLifeLab` 已接入 Forest 01 单图重建网格、16 骨实验骨架和 `TurnHop` 轻跳回正评审稿，并保存了转台和回正短片。**角色品质仍未达标**：脚掌接地、关节权重、落地重量感、清晰表情和真正舔毛均未通过视觉审核。

**首个 demo 继续使用 Godot 4。**它已经跑通真实 3D 旋转、骨骼动画、触摸和森林场景；眼下的瓶颈是角色资产，不是引擎。先前把“Unity 是正式角色首选”写成结论过早：公开竞品案例只能证明 Unity 可用，不能证明它会改善 Forest 01 的网格与动作。量产引擎须等同一套达标资产在真机上比较后决定。iOS HealthKit、Widget、Watch 等系统能力由原生层负责。

**单图 Pixal3D 网格只保留作造型参考，不再作为正式角色底模。**其大量断开毛发碎片、烘在贴图里的眼睛、缺失的口腔与舌头，以及没有可变形边环的腿部，已在自动绑定、体素重建、顶点色、局部换腿和 UV 转移实验中反复暴露。下一条制作路径是重新建连续四足与面部拓扑、手工蒙皮、独立眼睑与口舌控制；通过原尺寸画面和逐帧动作验收后才替换默认模型。详见 [制作与验收要求](../../art/forest01/PRODUCTION_BRIEF.md)。

## 竞品证据

| 产品 | 已确认 | 对本项目的用途 | 边界 |
|---|---|---|---|
| Finch | 目标完成为小鸟冒险提供能量，返程有故事。[官方产品页](https://finchcare.com/about-finch) | 习惯到陪伴反馈的闭环 | 客户端引擎和动画运行时未获官方证实 |
| Habbie | 复古风虚拟宠物，支持 Apple Health、iPhone/Watch、小组件及表盘功能。[App Store](https://apps.apple.com/us/app/habbie-habit-tracker-pet/id6468639991) | 健康数据和轻量入口的产品设计 | 引擎未公开；像素角色不是 Wildbound 的画面目标 |
| My Talking Tom Friends 2 | 开发团队公开说明使用 Unity，约 1000 条动画，并使用动画重定向、IK、注视、状态机和移动端渲染优化。[Unity 访谈](https://unity.com/blog/bringing-my-talking-tom-friends-2-to-life) | 成熟移动 3D 虚拟宠物的技术管线 | 美术风格和团队投入不能直接套用 |

Finch、Habbie 仅是产品循环与系统入口参照，不能作为角色质量标杆。详见 [竞品技术核查](competitor-tech-review.md)。

## 下一版角色质量闸门

先完成**一个**正式方向的原创 3D 角色：模型、统一骨架、材质、灯光，以及美术审核过的待机、看向用户、走步、起跳、腾空、落地、转身回正动作。背对用户时，角色应先判断朝向，再用完整动作回正；四足接地、重心、阴影、动作衔接需逐帧检查。任意角度拖动旋转后，不应突然扭转根节点或滑步。

先审角色转台与回正短片，再接入触摸交互。通过后在 iPhone 真机对比 Unity 和 Godot 使用同一模型的视觉、触摸延迟、内存、启动耗时和系统桥接成本。

## 候选定位

| 方案 | 定位 | 待验证 |
|---|---|---|
| Godot 4 + 原生 iOS 层 | 首个 3D demo；先验证正式角色资产与动作 | 真机表现和系统桥接 |
| Unity + 原生 iOS 层 | 达标角色资产后的量产对照候选 | Editor 账号许可、iOS 集成、包体和启动成本 |
| RealityKit + SwiftUI | 原生 3D 备选 | 同资产的骨骼动画、材质和制作效率 |
| Rive / Spine | 局部 2D 表情、Widget 或界面动画 | 不承担完整 360° 角色主渲染 |
| SceneKit | 现有原生样片基线 | 不作为新角色制作方向 |

## 资料

- `docs/reference/Wildbound_Product_Design_V1.1_CN.pdf`
- `docs/reference/Wildbound_Business_Plan_V1.7_CN.pdf`
- [Unity as a Library 官方说明](https://docs.unity3d.com/Manual/UnityasaLibrary.html)
- [Godot 官方 iOS 导出说明](https://docs.godotengine.org/en/latest/tutorials/export/exporting_for_ios.html)
