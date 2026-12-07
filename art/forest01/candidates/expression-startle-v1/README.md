# Startle v1: visual rejection

## Recoil v2/v3 (2026-12-08)

The motion compiler now accepts optional `channel_kinds` for translation
channels. `startle-recoil-v2.json` moves the root backward and up by a short
beat; `startle-recoil-v3.json` also adds a limb-fold channel. Both compile on
the current v10 mother without replacing the shipped asset. The editable v3
output is `startle-recoil-v3.blend`; its structural report records 31 bones,
14,958 triangles, 7.7 cm maximum root translation, 10.7 cm maximum skinned
vertex displacement, zero end translation/rotation seam, and no sampled mesh
penetration below the ground allowance.

I compared the [v2 peak](recoil-v2-peak.png), [v3 neutral](review-recoil-v3/threequarter/Startle/frame-001.png), [v3 peak three-quarter](review-recoil-v3/threequarter/Startle/frame-007.png), [v3 peak side](review-recoil-v3/side/Startle/frame-007.png), and [v3 peak front](review-recoil-v3/front/Startle/frame-007.png). V2 reads as a rigid hover. V3 changes limb angles but still lifts the whole character without a convincing push or startled face; the neutral eye shape stays unchanged. **Both fail semantic visual acceptance.** Neither is exported or connected to an event. A future pass needs an actual support-to-recoil weight shift, leg silhouette and widened-eye/mouth signal on the current character identity. More root displacement alone would amplify the hover.

To rebuild the v3 source:

```sh
blender -b --python-exit-code 1 --python script/compile-pet-motions.py -- \
  art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend \
  art/forest01/motion-profile-v1.json \
  art/forest01/candidates/expression-startle-v1/startle-recoil-v3.json \
  /tmp/startle-recoil-v3.blend
```

`tests/test_pet_motion_translation.py` checks the root translation, closure,
floor clearance and rejection of an unclosed planted loop. The existing
eight-action recipe also recompiles without translation channels.

## Original look-up study

`startle-only-v1.json` is an isolated 37-frame hand-authored study on the current v10 rig. Compile it with `script/compile-pet-motions.py` and render with `script/render-pet-motion-review.py`. It combines a quick head/neck lift, both ear flicks and a small tail counter-move, then recovers to the neutral pose. The structural report has 31 bones, 14,958 triangles, zero paw drift, zero loop seam, about 17.1° peak head rotation, and no new floor penetration. `review-v1/` holds fixed front, side and three-quarter onset, peak and recovery frames.

I inspected the [neutral](review-v1/threequarter/Startle/frame-001.png), [peak](review-v1/threequarter/Startle/frame-009.png), [recovery](review-v1/threequarter/Startle/frame-037.png), and [front peak](review-v1/front/Startle/frame-009.png) at full-character size. The pet simply looks upward; its eyes, trunk and stance do not convey surprise. **Visual reject.** Do not export, bind to an encounter, or mark `startle` ready. A future startle needs a readable whole-body recoil and widened-eye or mouth signal on a repaired rig. This study is independent of UniMate.
