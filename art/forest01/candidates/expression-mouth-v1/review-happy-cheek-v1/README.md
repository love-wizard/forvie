# HappyCheek expression probe (2026-12-04)

`build_happy_cheek_probe.py` adds one `HappyCheek` Shape Key to the body, visible face panel and extracted mouth panel of the current Forest Spirit smile candidate. The same coordinate falloff moves matching boundary vertices together. Its report records 12 body, 28 face and 20 mouth-panel vertices changed, 9.114 mm maximum displacement, zero measured duplicate-seam mismatch, 14,958 triangles and 31 bones. All rest coordinates and the zero-weight appearance are preserved. These are structural facts, not expression acceptance.

Matched [neutral](close/happycheek-front-neutral.png), [half](close/happycheek-front-half.png), [peak front](close/happycheek-front-open.png) and [peak side](close/happycheek-side-open.png) closeups show a stronger raised corner without a new visible panel seam. The [phone front peak](phone/happycheek-front-open.png) remains subtle. Combining the existing closed-eye atlas with full cheek weight and the painted smile gives a [cheerful front pose](closed-smile-phone/happycheek-front-open.png), but the [closed-eye neutral-mouth control](closed-neutral-phone/happycheek-front-neutral.png) reads similarly, and the [side pose](closed-smile-phone/happycheek-side-open.png) still lacks a visible mouth signal. **This does not pass D06 Happy.** It was not exported into RealityKit or connected to a live trigger. It isolates a viable seam-safe cheek control; the next pass needs an eye-corner change and stronger side-readable mouth-corner topology before simulator integration.

Rebuild the editable candidate from the repository root:

```sh
blender --python-exit-code 1 -b --python art/forest01/candidates/expression-mouth-v1/build_happy_cheek_probe.py -- \
  art/forest01/candidates/expression-mouth-v1/review-panel-smile-facing-bold-v1/mouth-panel-smile-facing-bold.blend \
  art/forest01/candidates/expression-mouth-v1/review-happy-cheek-v1/happy-cheek-v1.blend
blender --python-exit-code 1 -b --python art/forest01/candidates/expression-mouth-v1/render_mouth_open.py -- \
  art/forest01/candidates/expression-mouth-v1/review-happy-cheek-v1/happy-cheek-v1.blend \
  art/forest01/candidates/expression-mouth-v1/review-happy-cheek-v1/close --key HappyCheek
blender --python-exit-code 1 -b --python art/forest01/candidates/expression-mouth-v1/render_mouth_open.py -- \
  art/forest01/candidates/expression-mouth-v1/review-happy-cheek-v1/happy-cheek-v1.blend \
  art/forest01/candidates/expression-mouth-v1/review-happy-cheek-v1/closed-smile-phone \
  --key HappyCheek --phone-frame \
  --face-texture apps/ios/WildboundApp/Assets/ForestSpiritFaceClosed.png
```
