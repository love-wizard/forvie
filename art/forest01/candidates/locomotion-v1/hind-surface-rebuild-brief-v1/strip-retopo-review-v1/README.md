# Outer hind-leg strip retopology study

**Visual reject. Offline source only; do not export or integrate.** The lower section of the 269-face visible-leg selection is a single disk. Cutting faces whose centers lie between −0.44 and −0.22 m removes 135 faces and leaves one 39-edge loop. The [reproducible strip probe](build_hind_strip_probe.py) stitches a directed six-vertex ridge into that exact boundary, samples the old visible surface for rest positions, UVs, `Breathe` and skin weights, and keeps the original 60 boundary edges. The resulting body has 14,636 triangles. These are structural results, not an animation pass.

Matched 600 px reviews: [source neutral](source-neutral-side.png), [candidate neutral](candidate-neutral-side.png), [source 55° bend](source-bend-side.png), [candidate 55° bend](candidate-bend-side.png), [candidate three-quarter bend](candidate-bend-quarter.png). I rejected the result after visual inspection: the candidate has a bright ring and split-looking edge above the hind paw in neutral and a thin white seam at the bend, while the visible hind leg still reads as a straight bar. An earlier full-toe cut made claw fragments protrude; narrowing the cut preserved the paw shape but did not solve the knee. Neither version changed the App.

This bounds the next geometry task: the 39-edge cut is a stitchable boundary, but simply redistributing the old skin surface across a center ridge preserves the original straight silhouette. The replacement needs an intentionally sculpted knee volume with an outer crease and matching UV/color transition; compare the same neutral and 55° side and three-quarter views before adding another action curve. Preserve the unchanged source and rejected [editable probe](hind-strip-v2-rejected.blend) for comparison.

```sh
blender -b --python-exit-code 1 --python art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1/strip-retopo-review-v1/build_hind_strip_probe.py -- art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1/visible-outer-leg-r6.json /tmp/forest-spirit-hind-strip.blend
```
