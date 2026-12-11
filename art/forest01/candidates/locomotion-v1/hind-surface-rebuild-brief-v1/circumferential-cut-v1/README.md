# Complete hind-leg cut and signed bend check, 2026-12-11

**Decision:** the complete-leg face selection is a useful cut candidate; the diagnostic tube and signed-bend jump are **rejected for production**. The shipped mother, jump action and iOS asset are unchanged.

The earlier 269-face outer strip left an exposed inner shin. `select_hind_leg_core.py` instead constrains a connected selection to the near hind-leg volume on the exact v13 source. Its [selection report](review/selection-report.json) records 296 faces, all 212 lower-leg seed faces, and one simple 24-edge hip loop. The [neutral](review/selection-side-neutral.png) and [flight](review/selection-side-flight.png) overlays cover the visible hip-to-paw leg without taking the tail leaves. The report pins the source SHA-256 and face IDs; it is invalid if the source mesh or polygon order changes.

`build_hind_leg_tube_probe.py` uses that loop, removes the selected leg and adds eight 24-vertex rings plus a sole. The [tube report](review/tube-report.json) shows 14,834 triangles and the same 60 boundary/nonmanifold edges as the source. The [neutral](review/tube-side-neutral.png) and [flight](review/tube-side-flight.png) frames no longer have the old torn shin, but the paw is cylindrical and the hip shows white spikes. Under a -55° isolated knee bend, the [original mother](review/source-isolated-negative-bend-side.png) has a cleaner fold than the [tube](review/tube-isolated-negative-bend-side.png). Do not transfer this tube, its flat materials or its zeroed UVs into the app.

The original mother also folds in [three-quarter view](review/source-isolated-negative-bend-quarter.png) when the hind lower bone rotates -55° about world Y. The opposite +55° direction extends it. `probe_jump_signed_hind_bend.py` applies a bounded negative-angle curve to a copy of the baked v11 jump action. Its [report](review/signed-jump-report.json) measures about 27.4 cm of hind-toe change at frame 16 and under 1 µm of end-seam error. Even with that large joint change, the [side](review/signed-jump-side-apex.png) and [quarter](review/signed-jump-quarter-apex.png) airborne silhouettes still read as a suspended bounce with crowded rear feet. The existing frame-5 full-mesh penetration remains uncorrected. **Neither joint displacement nor seam closure passes the visual or ground gate.**

Reproduce the structural probes:

```sh
blender -b --python-exit-code 1 --python art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1/circumferential-cut-v1/select_hind_leg_core.py -- \
  art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend \
  art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1/visible-outer-leg-r6.json \
  /tmp/wb-hind-core-selection.blend
blender -b --python-exit-code 1 --python art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1/circumferential-cut-v1/build_hind_leg_tube_probe.py -- \
  art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend \
  /tmp/wb-hind-core-selection.json /tmp/wb-hind-core-tube.blend
blender -b --python-exit-code 1 --python art/forest01/candidates/locomotion-v1/probe_jump_signed_hind_bend.py -- \
  art/forest01/candidates/locomotion-v1/jump-inplace-v11.blend \
  /tmp/wb-jump-signed-hind-bend.blend /tmp/wb-jump-signed-hind-bend-review
```

Next action: author the jump silhouette using upper and lower leg, root timing and paw placement together on the current mother, then inspect fixed phone-scale onset/apex/landing and the full-mesh floor audit. Use the 24-edge cut only if a specific surface failure remains after that pose study; any replacement needs an anatomical paw, continuous hip, UVs and manually checked weights before promotion.
