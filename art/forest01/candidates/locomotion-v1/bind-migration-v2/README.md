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
- The skeleton bind matrices match all 19 migrated action-only packages in `../bind-migration-v1/migration-manifest.json`.
- **Pending:** normal-speed motion and interruption review, and real-device review. The ear-touch package also remains a non-identical source re-export. This candidate is not approved for App replacement.

## Isolated App result

The [2026-12-08 RealityKit review](runtime-review-20261208/README.md) used a copied iOS project containing this main and the 19 migrated clips. Nine targeted UI tests passed and the held closed-eye expression rendered correctly. The normal-speed run recording stayed near one raised-foreleg pose and **failed the visual gate**. Jump flight/landing and the other touch reactions still lack equivalent continuous review; do not replace the App main.
