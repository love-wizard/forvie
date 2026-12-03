# Forest Spirit paw touch candidate

`RaisePawV3` is an editable, animation-only candidate. Its recipe is `raise-paw-recipe-v3.json`, Blender source is `raise-paw-v3.blend`, and exported package is `raise-paw-v3.usdz`. It was authored locally without UniMate weights or generated motion.

The iOS Debug probe projects the resting front-right paw tip into the live view and classifies a short tap near that point. Two iPhone 17 simulator UI tests passed: direct front touch and fixed three-quarter touch. They measured the front-right lower-leg response, idle recovery, and preservation of the adjacent body tap. The six full-screen frames are in [`simulator-touch-v1`](simulator-touch-v1/manifest.json).

**Visual decision: rejected for production.** Front view shows lift and recovery, but in the three-quarter phone view the lifted paw overlaps the dark chest leaf and the other foreleg. The pose reads as doubled feet rather than an offered paw. Bone-angle assertions and a valid touch classification cannot resolve this. The asset stays Debug-only; Release excludes it.

Next revision should separate the raised paw from both chest leaves and the planted foreleg in the phone silhouette. Review continuous front and three-quarter playback and the return seam, then repeat live touch, interruption, Reduce Motion, and device checks before promotion.

## Projection and skinning pass (2026-12-04)

The v3 `raise_spread` channel moved the front-right toe from `y=-0.120 m` **inward** to `y=-0.006 m` at frame 26. That explains the chest overlap in the phone screenshot. Recipes v4–v8 test outward shoulder spread, lift, elbow tuck, and wrist angle without changing the shipped rig. Build any recipe with `script/build-pet-motions.sh` and the v3 `.blend` as source. `script/audit-paw-screen.py` projects the toe and three support toes through the same square fixed camera used by the motion renderer; its fractions are diagnostics, not visual approval.

| Candidate | World toe lift | Three-quarter screen lift | Closest support toe | Chest skin excursion | Visual result |
| --- | ---: | ---: | ---: | ---: | --- |
| v3 | 7.9 cm | 6.3% | 6.9% | 9.1 mm | Phone quarter view merges with chest. |
| v5 | 11.7 cm | 4.4% | 7.7% | 15.8 mm | Forward reach cancels visible lift in the elevated camera. |
| v6 | 19.0 cm | 10.5% | 5.0% | 20.3 mm | Phone quarter view overlaps the rear foot; chest fur has dark cracks. |
| v8 | 25.4 cm | 17.0% | 8.4% | 17.5 mm | Phone quarter view folds the paw across the chest, leaving a black gap. |

The v6 [`front/quarter phone captures`](simulator-touch-v6/manifest.json) and v8 [`quarter capture`](simulator-touch-v8/manifest.json) came from isolated app copies with only the candidate USDZ and preview action name swapped. The built Debug bundles' candidate USDZ hashes match the source packages. The two v6 touch UI tests and the v8 quarter touch UI test passed. Both candidates are **visually rejected**. v6/v8 USDZ pass `usdchecker --arkit` and have the same 31-joint order and bind as the current App main; package validity did not prevent the rendering defects. The v6 61-frame [three-quarter clip](raise-paw-v6-threequarter.mp4) is retained for motion review.

The worst chest vertex in v6 (`3308`, around `(0.143, -0.084, -0.118) m`) has about 14.9% `front_r_upper` influence next to a vertex dominated by `chest`. Raising the shoulder pulls this visible fur boundary roughly 20 mm. This is a deformation concern, but it does not by itself explain the black slashes: a textured `UnlitMaterial` on the same animated mesh removed most slashes in the [isolated phone capture](simulator-touch-v6-unlit/quarter/raised.png), while the PBR capture retained them. Inspect deformed normals, tangents and self-shadow before changing the **main** mesh weights; an animation-only USDZ cannot repair that mesh. Any mesh change requires neutral parity and existing-action regression. Do not promote v6 or v8 because their touch tests passed.

The v9 recipe tried a forward and outward paw extension with less elbow fold. Its structural report passed, but fixed front, side and three-quarter peak frames still show the paw hanging below the chest instead of reaching the user. The three-quarter projected toe moved only 3.8% of frame width from the nearest hind toe, worse than v6's 5.0%. **Visual rejection; no phone build was warranted.** For later candidates, use `script/render-pet-motion-review.py ... --views=threequarter` to catch this before USDZ export. A new approach needs an anatomically legible foreleg pose and a clear paw silhouette at phone size, not another increase in toe lift alone.
