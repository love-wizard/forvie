# Forest Spirit GreetBow review candidate

`greet-bow-recipe-v1.json` authors a 76-frame grounded greeting on the current
v10 chest-safe mother rig. The pet first raises its attention, bows once,
holds while the tail sways gently, and returns to neutral. The editable
`greet-bow-v1.blend` and structural report retain 31 bones, 14,958 triangles,
planted paws and a zero-error return. The [front](review-v1/front/GreetBow/frame-023.png),
[side](review-v1/side/GreetBow/frame-023.png) and
[three-quarter](review-v1/threequarter/GreetBow/frame-023.png) peak renders
show a readable head bow without an obvious chest or face tear. The subtle
tail sway does not read clearly in those stills.

The [30 fps three-quarter sequence](greet-bow-v1-threequarter.mp4),
[normal-speed simulator clip](greet-bow-phone-simulator-v1.mp4) and
[source-frame contact sheet](greet-bow-phone-sheet-v1.png) are review evidence.
The front phone view shows a continuous bow, eye closure and recovery. The
[frame audit](greet-bow-phone-audit-v1.json) records a 0.246 P90 silhouette
change but cannot approve surface quality. At the apex, thin dark marks appear
in the chest feather layers, visible in the [held phone frame](simulator-v1/held.png).
A second recipe with less neck bend (14° to 6°)
and more head bend (24° to 32°) kept the bow readable but did not remove the
marks in the [v2 phone peak](simulator-v2-peak.png). Its
[recipe](greet-bow-recipe-v2.json) is retained as a failed surface
probe; the Debug app preview uses v1. The chest geometry, layer spacing or
weights need repair before production acceptance.

The [USDZ](greet-bow-v1.usdz) is kept for RealityKit review. It passes
`usdchecker --arkit`; the production main and clip have the same 31 ordered
joints and identical bind matrices. The six reported rest-transform
differences are recorded separately in `greet-bow-v1-bind.json`.

The App bundles the identical clip as `ForestSpiritGreetBowPreview.usdz` only
in Debug. The preview pairs the bow with a temporary closed-eye face state and
restores the approved open-eye neutral. The candidate still needs a clean
chest at peak, a side phone review, interruption check and physical-device
acceptance. It is **not** a shipped `GreetBow` interaction or a completed D06
expression.

## Split-face surface diagnosis (v8)

At frame 23, matching lit and unlit renders retained the chest marks. The
reusable `script/audit-pet-pixel-uv.py` maps a pixel from the fixed review camera
to the evaluated skinned triangle and UV. Pixels `(543,566)` and `(612,560)`
hit source faces 935 and 9920; their atlas samples lie on tan/green rather than
the cream chest. The diagnostic updates Blender's view layer after placing the
camera; an unupdated camera matrix silently gives wrong ray directions.

`apply_chest_repair_to_split_face.py` moves three existing feather vertices in
both Basis and Breathe shape keys and maps seven chest faces to a cream atlas
sample. It builds `greet-bow-v8-split-face.blend` from the production split-face
mother, preserving the 236-triangle face panel and its separate material. The
v8 Debug main USDZ passes ARKit validation and retains all 31 joint paths with
unchanged bind matrices. A single-material intermediate had an open-eye bow
throughout because the app's face-material switch could not locate its panel;
it was rejected.

The v8 simulator UI test passes for [neutral](simulator-v8/neutral.png),
[held closed eyes](simulator-v8/held.png), and
[recovery](simulator-v8/recovered.png). Visual comparison at phone size shows fewer chest marks but residual dark lines
and a harder pale shoulder edge at the held pose. **The v8 surface still fails
phone visual acceptance.** It is selected only by the Debug
`-forestSpiritGreetBowPreview` flag; Release excludes its main USDZ. The
production pet and normal interactions are unchanged. A further local surface
and UV rebuild is needed before side/three-quarter phone and device review.

### Layer-depth review after v8

The [lit](review-surface-v8/lit-front.png) and
[unlit](review-surface-v8/unlit-front.png) 900 px frame-23 renders isolate two
contributors: atlas color on a few faces and close feather shells that shade
each other. `script/audit-pet-pixel-uv.py --action-source ... --layers 4`
produces [the surface report](surface-layer-audit-v8.json). At pixel `(486,509)`
the visible back-facing face 2527 lies just 0.608 mm ahead of front-facing face
2531, with another face 0.688 mm behind that. Other upper-chest rays also hit
several shells within millimeters. A single UV sample cannot repair their
crossings and self-shadow.

Three isolated probes were reviewed at the same frame and rejected:

- [Three more cream UV faces](review-surface-v8/uv-only-rejected.png) changed
  just 71 front-view pixels above a 5/255 channel difference and left the
  overlapping feather silhouettes intact.
- [Flipping two visible back-facing faces](review-surface-v8/normal-flip-rejected.png)
  opened a black wedge below the chin. The first back-facing hit is part of a
  thin layered shell, not an isolated mistaken normal.
- [Recessing that triangle's three vertices by 3 mm](review-surface-v8/recess-rejected.png)
  softened a small upper crease but retained the jagged chest cluster and did
  not pass visual review.

The earlier 72k-triangle skinned [hero source at the same bow frame](review-surface-v8/highres-source-rejected.png)
shows denser, darker chest fragments. It cannot be copied directly as a clean
replacement patch; the new local topology must be intentionally modeled.

The next asset change must replace the local intersecting feather cluster with
intentional connected topology and continuous cream UVs, retain the 14,958
triangle budget and split-face material, then recheck neutral, bow hold, side,
three-quarter, phone playback and interruption. None of the three probes
changed the Debug app package or production pet.

## Connected chest surface review (v17, 2026-12-04)

`build_chest_surface_v17.py` replaces 159 crossing right-chest faces with 18
triangles over two connected holes. The editable `greet-bow-v17-chest.blend`
retains the separate 236-triangle face, Basis and Breathe shape keys, 31 bones,
and HeroIdle. The exported main has 14,817 total triangles. `usdchecker
--arkit` succeeds; `greet-bow-v17-bind.json` confirms identical 31-joint order
and bind matrices to the GreetBow action package.

The actual iPhone simulator Debug preview was reviewed at [front neutral](review-v17/phone-front-neutral.png),
[front hold](review-v17/phone-front-held.png),
[three-quarter hold](review-v17/phone-quarter-held.png), and
[side hold](review-v17/phone-side-held.png). The bow reads, eyes close and
recover, paws stay visually grounded, and the former dark chest crossings are
substantially reduced. The right chest is now flatter than the approved
left-side feather cluster in neutral, so **surface detail has not passed final
art acceptance**. The side ear texture also has pre-existing blotchy areas.
Keep this surface and its fixed-angle launch flags in Debug only; Release
excludes the main and action preview packages. Interruption and physical-device
review remain untested. This is an editable base for sculpting controlled
feather relief, not a production interaction.

### Ear underside at the held bow

The fixed 900 px front render has a black wedge inside the near ear at frame
23. [Seven pixel rays](greet-bow-ear-layer-audit-v17.json) show green/yellow
atlas samples on the visible triangles, while most first hits face away from
the camera and sit about 1.8–4.8 mm in front of a front-facing ear layer.
The texture alone does not explain the black wedge. A 4 px grid over the dark
region identified [eight frequently dark first-hit faces](greet-bow-ear-dark-face-set-v17.json).

Three isolated changes were visually rejected: [deleting six faces](review-v17/ear-six-face-delete-rejected.png)
exposed black strips, [recessing their vertices 12 mm](review-v17/ear-12mm-recess-rejected.png)
opened long dark gaps, and [flipping eight dark faces](review-v17/ear-eight-face-flip-rejected.png)
left blocky dark islands. None changed the editable v17 candidate or the app.
Repair the overlapping ear inner shell as a connected surface, preserving its
approved cream/peach rim and outer silhouette; then repeat neutral and bow
holds in front, side and phone views. This ear defect is an additional reason
v17 has not passed art acceptance.

## Bounded ear shell replacement (v21, 2026-12-04)

`build_ear_surface_v21.py` identifies one overlapping inner-ear UV island by
rest-space bounds and UV coordinates. It replaces 29 faces with a connected
15-triangle fill across a 17-edge boundary. The neutral front and held
front/three-quarter/side offline views keep the approved outer ear and cream
rim while reducing the black wedge. The candidate remains at 14,803 triangles,
31 bones and two materials; ARKit and GreetBow bind checks pass. The total
boundary-edge count is unchanged at 93, but existing nonmanifold edges rise
from 298 to 329, so **the ear topology is not production accepted**.

The first [phone hold](review-v21/phone-material-slot-broken.png) was a valuable
failure: the body became black and eyes stayed open while the UI status claimed
closed eyes. This new USDZ imported body before face; the app's old rule assumed
every two-material asset had face at index 0 and wrote the closed-eye texture
onto the body. The runtime now selects the face by its imported material name
on iOS 18+, with an explicit resource-specific fallback on older systems.
The GreetBow UI test also samples the rendered chest region so this error
cannot pass on status text alone.

After the fix, the actual simulator shows [front neutral](review-v21/phone-front-neutral.png),
[front closed-eye hold](review-v21/phone-front-held.png),
[recovery](review-v21/phone-front-recovered.png),
[three-quarter hold](review-v21/phone-quarter-held.png), and
[side hold](review-v21/phone-side-held.png) without body-wide black regions.
The near-ear dark wedge is smaller, though thin dark folds remain at the base.
The right chest remains flatter than the approved left side. Keep v21 Debug
only; interruption, physical-device performance and final art acceptance are
still open. In particular, a passing `usdchecker` and bind audit do not clear
the increased nonmanifold count or the remaining ear shading.

### Orphan-edge cleanup (v22)

The 31 extra nonmanifold edges in v21 were unused wire edges left behind by
`FACES_ONLY` deletion, not newly opened ear seams. `build_ear_surface_v22.py`
removes exactly those new wire edges after the hole fill while keeping the
pre-existing 205 wire edges. Its [report](greet-bow-v22-ear.json) records 93
boundary and 298 nonmanifold edges both before and after, with 7,234 vertices,
14,803 total triangles and 31 bones. The reusable
`script/audit-pet-surface-parity.py` confirms the v21/v22 body faces, UVs,
materials, shape-key positions and vertex weights have the same SHA-256
fingerprint; only the edge count changes, 22,133 to 22,102. The
[animation parity report](greet-bow-v22-animation-parity.json) also shows
identical 31-joint samples with zero numeric delta. The v22 USDZ
passes `usdchecker --arkit` and the action binding audit. The Debug preview
now uses v22. The actual simulator [neutral](review-v22/phone-front-neutral.png),
[front hold](review-v22/phone-front-held.png),
[recovery](review-v22/phone-front-recovered.png),
[three-quarter hold](review-v22/phone-quarter-held.png) and
[side hold](review-v22/phone-side-held.png) were visually checked; body color,
eye closure and recovery remain correct. Ear-root shading, flat chest detail,
interruption and device acceptance still need work. The inherited 298
nonmanifold edges also require a separate source-mesh cleanup before art
acceptance.

Rebuild the current Debug main from v17:

```sh
blender --python-exit-code 1 -b --python \
  art/forest01/candidates/interaction-greet-bow-v1/build_ear_surface_v22.py -- \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v17-chest.blend \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v22-ear.blend
blender --python-exit-code 1 -b --python \
  art/forest01/candidates/expression-eye-v1/export_split_face_usdz.py -- \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v22-ear.blend \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v22-main.usdz \
  --expected-triangles=14803
```

Rebuild this Debug main from the v8 split-face mother:

```sh
blender --python-exit-code 1 -b --python \
  art/forest01/candidates/interaction-greet-bow-v1/build_chest_surface_v17.py -- \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v8-split-face.blend \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v17-chest.blend
blender --python-exit-code 1 -b --python \
  art/forest01/candidates/expression-eye-v1/export_split_face_usdz.py -- \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v17-chest.blend \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v17-main.usdz \
  --expected-triangles=14817
```

Original v1 rebuild from the repository root:

```sh
script/build-pet-motions.sh \
  art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend \
  art/forest01/motion-profile-v1.json \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-recipe-v1.json \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v1.blend \
  art/forest01/candidates/interaction-greet-bow-v1/review-v1
blender --python-exit-code 1 -b --python script/export-pet-action-only.py -- \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v1.blend \
  WB_FS_v1.0_GreetBow \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v1-raw.usdc
python3 script/repackage-pet-action-usdz.py \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v1-raw.usdc \
  art/forest01/candidates/expression-curious-v1/curious-look-v0-shell.usdz \
  art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v1.usdz
```
