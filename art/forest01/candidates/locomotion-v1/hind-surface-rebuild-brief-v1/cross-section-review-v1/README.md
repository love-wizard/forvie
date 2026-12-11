# Full hind patch with directed cross-sections — 2026-12-11

**Visual decision: rejected.** [Editable offline candidate](hind-cross-section-v1-rejected.blend) replaces the same 269 outer hind-leg faces on a copy of the v13 mother. Unlike the prior single-ridge fill, [the reproducible builder](build_hind_cross_section_probe.py) uses two lengthwise rails and 11 directed foot, hock, knee and hip cross-sections. The 67-edge cut remains stitched: existing and candidate boundary and nonmanifold edge counts are all 60, and the body has 14,564 triangles. The cream material is diagnostic and has no production UV work. The app main and motion packages are unchanged.

I compared the [matched current/candidate sheet](matched-neutral-flight.jpg) at neutral side, jump-flight side and jump-flight three-quarter with the same camera and light. The candidate reveals pale shredded surfaces along the shin even at neutral. In flight its hip-to-paw patch twists into a thin torn strip; the knee still does not read as a clean quadruped fold. The same failure is visible from three-quarter. The original mother has separate dark shoulder/neck gaps in flight; those are not caused by this patch.

This establishes a stronger boundary diagnosis than the single-ridge attempt: **adding cross-sections inside the selected 67-edge contour does not repair the leg.** That contour crosses layered haunch and paw material and does not isolate a sound circumferential limb surface. The next cut must account for the complete outer and inner leg layers and join a continuous thigh, knee, hock and paw volume to the body; then repaint UVs and weights and rerun neutral, deep-bend, motion and phone checks. Do not export this candidate or tune gait curves on it.

Rebuild from repository root:

```sh
blender -b --python-exit-code 1 --python \
  art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1/cross-section-review-v1/build_hind_cross_section_probe.py -- \
  art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend \
  art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1/visible-outer-leg-r6.json \
  /tmp/hind-cross-section.blend
```

`tests/test_hind_strip_probe.py` checks that the source stays untouched and that the offline candidate preserves the prior mesh boundary. Those checks do not reverse the visual rejection.
