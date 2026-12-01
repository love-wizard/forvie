# 竞品技术核查：Finch、Habbie 与 3D 角色参照

核查日期：2026-11-25。这里只记录公开来源可验证的事实；产品表现与内部实现不能混为一谈。选型结论见 [角色引擎决策](engine-decision.md)。

| 产品 | 可验证信息 | 未公开或不可推断 | Wildbound 参考点 |
|---|---|---|---|
| Finch | 完成日常目标后，小鸟获得能量去冒险，并带回故事。[官方产品页](https://finchcare.com/about-finch) | 客户端框架、角色运行时、动画格式；招聘岗位要求不能证明上线 App 的实现 | 习惯与陪伴反馈 |
| Habbie | 复古风宠物、Apple Health、iPhone 和 Apple Watch、小组件与表盘功能。[App Store](https://apps.apple.com/us/app/habbie-habit-tracker-pet/id6468639991) | 客户端引擎、角色渲染实现 | HealthKit／Watch／Widget 的产品入口 |
| My Talking Tom Friends 2 | 开发者访谈明确使用 Unity；近 1000 条动画、状态机、动画重定向、IK、注视和移动端优化。[Unity 访谈](https://unity.com/blog/bringing-my-talking-tom-friends-2-to-life) | 美术风格和团队成本不能直接套用 | 3D 虚拟宠物的角色技术管线 |

结论：Finch 和 Habbie 值得研究的是**完成行为后，宠物如何回应**；它们的角色画面与动作不构成 Wildbound 的质量标杆。自然 360° 旋转和自主回正须从原创 3D 资产、绑定、动画、灯光与交互共同验证。当前 Godot 狐狸仅为技术占位。
