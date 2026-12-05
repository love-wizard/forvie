# 森灵耳内叶片 v4：离线候选，未通过手机验收

本候选从鞠躬 Debug 母版 `greet-bow-v22-ear.blend` 出发。用正面固定机位的像素→面→UV 反查，把耳内 64 个原面在同一贴图岛上的 V 坐标连续压入桃色区，再投射三片较窄的白叶。白叶共 81 顶点、96 三角面，按命中耳面传入 `ear_l_base`、`ear_l_tip`、`head` 权重。合并后身体 14,663 面，加独立眼鼻脸板 236 面，总计 **14,899 面、31 骨**，仍在 15k 预算内。原身体的法线传递修改器仅作用于原 7,234 顶点，避免把新叶片照黑。可编辑源与构建脚本为 [`ear-inner-v4.blend`](ear-inner-v4.blend)、[`build_ear_inner_v4.py`](build_ear_inner_v4.py)。

亲自对照同机位的[正面](review/front.png)、[三分之四](review/threequarter.png)、[侧面](review/side.png)、[背面](review/back.png)：桃色底面的旧白碎纹明显减少，三片白叶比 v22 的锯齿纹更连贯；侧面仍露窄白片，叶片与耳根的过渡还未达到正式美术标准。[直接叠桃色衬底](review/underlay-rejected.png)形成硬边补丁，已否决。最初把白叶并入身体时，母版法线传递误作用于新顶点，离线叶片变黑；限定原身体顶点后离线画面恢复。这个故障与补救步骤已写入制作 skill。

后续用 [`audit_residual_ear.py`](audit_residual_ear.py) 对正面复核图的右耳区域每隔 2 像素反查可见身体面，输出[残留亮色面与 UV 报告](ear-residual-v4.json)。亮色筛选命中 49 个原身体面；其中 233（UV 中心约 0.895/0.581）和 7253（约 0.916/0.777）明确落在 v4 所压缩的 0.52–0.555/0.34–0.40 区域之外。两面与原身体同属 14,567 面的连通网格，不是可直接删除的独立碎片。筛选也包含耳根原有白色装饰和亮边，不能把全部 49 面视为缺陷面；它足以说明单一区域 UV 压缩无法清掉所有白纹。下一稿须先在正面与侧面区分装饰、衬里和错位烘焙，再按实际可见面重建连续耳面与局部 UV，不能直接把这 49 面统一刷成桃色。

[`ear-inner-v4.usdz`](ear-inner-v4.usdz) 由仓库内可编辑源导出，通过 `usdchecker --arkit`；[骨架报告](ear-inner-v4-bind.json)确认与鞠躬动作包 31 骨同序、绑定矩阵零差。结构通过仅证明可导入格式和绑定契约，不代表手机显示正确。

手机验收**未通过**。第一次 iOS 定向运行在等待“Greet bow preview ready”时超时，结果包 `Test-Wildbound-2026.12.04_18-26-30-+0800.xcresult` 为 0/1；附件的[中性画面](review/phone-first-join-failed.png)仍显示旧闪电形纹，不能用状态文字推断白叶显示。第二次换成法线修正版后，Xcode 报 `mkstemp: No such file or directory`，结果包损坏，不能取得可靠测试结论。两次试验后均恢复 App 的 v22 Debug 主包，正式 `ForestSpirit.usdz` 从未替换。v4 保留为**离线研究候选**，不能计入 D06/D07/D08 完成。

重建（仓库根目录）：

```sh
blender --python-exit-code 1 -b --python \
  art/forest01/candidates/ear-inner-topology-review-v4/build_ear_inner_v4.py -- \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v22-ear.blend \
  art/forest01/candidates/ear-inner-topology-review-v4/ear-inner-v4.blend \
  art/forest01/candidates/ear-inner-topology-review-v4/review/ear
blender --python-exit-code 1 -b --python \
  art/forest01/candidates/expression-eye-v1/export_split_face_usdz.py -- \
  art/forest01/candidates/ear-inner-topology-review-v4/ear-inner-v4.blend \
  art/forest01/candidates/ear-inner-topology-review-v4/ear-inner-v4.usdz \
  --expected-triangles=14899
blender --python-exit-code 1 -b --python \
  art/forest01/candidates/ear-inner-topology-review-v4/audit_residual_ear.py -- \
  art/forest01/candidates/ear-inner-topology-review-v4/ear-inner-v4.blend \
  art/forest01/candidates/ear-inner-topology-review-v4/review/front.png \
  art/forest01/candidates/ear-inner-topology-review-v4/ear-residual-v4.json
```

下一步先处理侧面窄白片及耳根连接，再在独立模拟器验证材质、闭眼、鞠躬峰值和打断；真实 iPhone 仍是单独验收门槛。
