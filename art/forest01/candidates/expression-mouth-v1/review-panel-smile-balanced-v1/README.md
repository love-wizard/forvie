# 微笑口线加粗试稿（未通过视觉闸门）

在可编辑 `mouth-panel-smile-v1.blend` 上，`bake_mouth_smile_probe.py` 保留原版配方，并增加 `--bold-smile` 与 `--balanced-smile` 两种可复现的局部口线参数。两组试稿的中性嘴板贴图与原版逐像素一致，只改变微笑状态。可编辑文件、两张贴图及正侧近景和手机画幅都保存在本目录；更粗的对照稿在相邻 `review-panel-smile-bold-v1/`。

自行查看[平衡稿正面](close/smile-front-neutral.png)、[平衡稿侧面](close/smile-side-neutral.png)、[手机侧面](phone/smile-side-neutral.png)后，结论是：正面笑意更清楚，侧面鼻口前缘却仍形成深色贴片；加粗稿更明显。原版调试 USDZ 的手机[正面](../review-panel-smile-usd-v1/simulator-rotation-strong/0CDCBB7A-9C5D-4FA5-A1B9-84F744B5BAE3.png)、[三分之四](../review-panel-smile-usd-v1/simulator-rotation-strong/2DF02CBF-D49C-48C9-8F35-63FA21737A9C.png)、[继续转身](../review-panel-smile-usd-v1/simulator-rotation-strong/E725459B-A118-4686-993D-1C4259107EA6.png)图则显示口线随转身变得难辨。**三版都不能据此升为正式「开心」表情**，也没有替换正式 App 资源。

下一版要重做可见口角与侧面过渡，让笑意同时由眼睑、脸颊和口部表达；必须在真实手机尺寸连续转身、触摸保持及中断恢复中复核，不能只用近景正面和结构测试判定通过。
