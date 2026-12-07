# Forest Spirit v13 split-face migration

Offline main-model candidate for the four-leg-flex rig. It preserves the production face atlas and body texture while transferring source skin weights onto the split face/body meshes. The current App asset remains v10.

## Reproduce

Run Blender with `--python-exit-code 1 -b --python` and pass these arguments after `--`:

1. `art/forest01/candidates/expression-eye-v1/align_face_atlas_skin.py art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend --adopt-rig`
2. `art/forest01/candidates/expression-eye-v1/compare_face_atlas_deformation.py art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend art/forest01/candidates/locomotion-v1/bind-migration-v2/deformation-parity.json`
3. `art/forest01/candidates/expression-eye-v1/export_split_face_usdz.py art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.usdz`

## Evidence and remaining gates

- 14,958 split triangles map to the v13 rest mesh; 31 bones; five idle frames have zero measured world-position difference.
- The exported USDZ passes `usdchecker --arkit`. Its two texture files are byte-identical to the production v10 main USDZ; face/body mesh order is identical.
- Fixed-camera side and three-quarter neutral renders are pixel-identical to the v10 split-face source. See `review/neutral-*.png` and `review/v10-*.png`.
- The skeleton bind matrices match all 19 current action-only packages in `migration-manifest-v2.json`. The independent `migration-verification-v2.json` rechecked all 19 packages for ARKit and v13 binding: **19/19** each. Eighteen source-parity verdicts carry forward from the first migration; current EarTouch v4 source parity was rechecked separately.
- The current 43-frame `ForestSpiritEarTouch.usdz` was missing from the first migration: that older candidate had 31 frames. `ear-touch-v4-source-parity.json` proves the v4 Blender source reproduces the shipped 43-frame animation with zero numeric difference. Retargeting it to v13 changed the evaluated mesh by at most 0.000000148 m; `ForestSpiritEarTouch-v13.usdz` has matching v13 bind matrices. Use a v13 action shell when repackaging, because the shipped v10 shell reintroduced eight incompatible bind joints.
- **Pending:** full-speed motion and interruption review for the complete action library, plus real-device review. Structural coverage is complete but this candidate is not approved for App replacement.

## Isolated App result

The [2026-12-08 RealityKit review](runtime-review-20261208/README.md) used a copied iOS project containing this main and the migrated clips. Nine initial targeted UI tests passed and the held closed-eye expression rendered correctly. The separate Debug run preview looked nearly static, but a later main-scene cross-check showed visible v13 run poses; full-speed run quality remains open. The new v13 ear-touch package passed a targeted UI test and a before/peak/recovery phone-frame check. A v10 in-place jump candidate passed three-view simulator visibility, while the earlier directional leap left the fixed camera. These are separate gates, not approval to replace the App main.
