# Surface-facing mouth smile review (2026-12-04)

`bake_mouth_smile_probe.py --bold-smile --surface-facing-smile` bakes a wider smile line but fades its dark pigment where the mouth-panel normal turns toward the side. The same source mesh, UV layout, neutral atlas and camera are used as the preceding bold and balanced probes. The editable `.blend`, packed neutral/smile textures, [front closeup](close/mouth-front-neutral.png), [side closeup](close/mouth-side-neutral.png), and [front](phone/mouth-front-neutral.png) / [side](phone/mouth-side-neutral.png) phone-framing renders are local review evidence.

Visual review: the obvious side-facing dark patch in the [balanced version](../review-panel-smile-balanced-v1/close/smile-side-neutral.png) is much reduced, while the front closeup still shows a curved mouth. In a matched mouth crop, the old bold profile darkened 1,091 side pixels by over 15 RGB levels; the new profile darkens 599, though it also reduces the corresponding front count from 2,706 to 1,973. The exact crop is diagnostic, not an expression-quality score.

The exported three-material USDZ passed `usdchecker --arkit` and a 31-joint skeleton/bind/rest comparison with the shipped main. I temporarily loaded it in the existing Debug preview and ran `testMouthPanelSmileTurnedVisualReviewCapturesFrames` on the iPhone 17 / iOS 26.5 simulator (1/1 passed). [Front](simulator-rotation/phone-front.png) and [three-quarter](simulator-rotation/phone-threequarter.png) frames show correct materials and an intact pet, but the smile differs too little from the approved neutral face at real phone size; at profile yaw it nearly disappears. **Visual reject for a distinct `Happy` expression.** The Debug preview resource was restored, and no Release resource changed. A future version needs a visible cheek/eye change and a natural mouth-corner transition on the same character. Review the combined face in front, three-quarter and side views, then verify a continuous phone interaction and recovery before integration.

Rebuild from the repository root:

```sh
blender --python-exit-code 1 -b --python art/forest01/candidates/expression-mouth-v1/bake_mouth_smile_probe.py -- \
  art/forest01/candidates/expression-mouth-v1/mouth-panel-smile-v1.blend \
  art/forest01/candidates/expression-mouth-v1/review-panel-smile-facing-bold-v1/mouth-panel-smile-facing-bold.blend \
  --bold-smile --surface-facing-smile
blender --python-exit-code 1 -b --python art/forest01/candidates/expression-mouth-v1/export_mouth_panel_usdz.py -- \
  art/forest01/candidates/expression-mouth-v1/review-panel-smile-facing-bold-v1/mouth-panel-smile-facing-bold.blend \
  art/forest01/candidates/expression-mouth-v1/review-panel-smile-facing-bold-v1/mouth-panel-smile-facing-bold.usdz
usdchecker --arkit art/forest01/candidates/expression-mouth-v1/review-panel-smile-facing-bold-v1/mouth-panel-smile-facing-bold.usdz
```
