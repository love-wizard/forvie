# Life Lab 视觉资产

当前展示的 3D 狐狸是 `models/forest01-pixal3d-rigged.glb`，由本工程的原创单角色图经 [Pixal3D](https://huggingface.co/TencentARC/Pixal3D) 生成，再由 Blender 简化和初步绑定。未经简化的源文件、可编辑 Blender 工程和评审短片位于 `art/forest01/`。Godot 当前提供网格 360° 查看、待机、触摸抬头、抓取姿态和带初版四肢动作的侧向或背向轻跳回正；脚掌接地与动作质量尚待审核。`models/forest01-pixal3d-demo.glb` 是未绑定的中间资产。

旧占位资产 `models/bake3d-fox-animated.glb` 保留供历史对照：**“Fox” by Bake3D (https://bake3d.ai), licensed under CC BY 4.0**。来源：https://bake3d.ai/free-3d-models 。Godot 导入时会从 GLB 提取 `models/bake3d-fox-animated_baseColor.jpg`。

`forest-spirit-v1.png` 和 `forest-clearing-v1.png` 是 2026-11-25 为早期 2.5D 方案生成的原创位图，目前不在主画面显示。对应曲面和着色器代码保留供历史对比。

`sunlit-forest-v2.png` 是 2026-11-25 为 3D 样片生成的原创林地背景位图。它只用于远景；可旋转角色仍是独立骨骼 3D 模型。
