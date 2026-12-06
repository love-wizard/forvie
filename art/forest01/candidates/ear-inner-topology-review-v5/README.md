# Forest Spirit inner ear v5 — Debug review

This is an editable, **Debug-only** visual candidate for the greet bow. The formal `ForestSpirit.usdz` is unchanged. Commercial use of the UniMate weights has not been licensed; this local ear repair does not change that review constraint.

## Rebuild

Start with the packed `../ear-inner-topology-review-v4/ear-inner-v4.blend`. From the repository root:

```sh
blender --python-exit-code 1 -b --python art/forest01/candidates/ear-inner-topology-review-v5/build_ear_inner_v5.py -- art/forest01/candidates/ear-inner-topology-review-v4/ear-inner-v4.blend art/forest01/candidates/ear-inner-topology-review-v5/ear-inner-v5.blend art/forest01/candidates/ear-inner-topology-review-v5/review/ear
blender --python-exit-code 1 -b --python art/forest01/candidates/expression-eye-v1/export_split_face_usdz.py -- art/forest01/candidates/ear-inner-topology-review-v5/ear-inner-v5.blend art/forest01/candidates/ear-inner-topology-review-v5/ear-inner-v5.usdz --expected-triangles=14899
usdchecker --arkit art/forest01/candidates/ear-inner-topology-review-v5/ear-inner-v5.usdz
```

The packed `.blend`, `ear-inner-v5.usdz`, export reports and fixed front/three-quarter/side/back renders are kept here. `ear-inner-v5.json` records **14,899 triangles and 31 bones**; `ear-inner-v5-bind.json` records identical joint order and bind/rest matrices against the v22 bow mother. `usdchecker --arkit` passes. The builder verifies original body face vertices and Shape Key coordinates are unchanged.

Seven visible original-body face IDs (`233, 235, 237, 238, 7226, 7253, 7268`) still sampled stray bright ear-atlas islands after v4. Their loops now sample peach at UV `(0.525, 0.344)`. A wider peach overlay looked flat, and lowering the leaf offset exposed jagged fragments in front; both were rejected.

The first v5 offline render looked clean, but [the first phone neutral frame](review/phone/before-flip-neutral.png) lost most of the three white leaves. Cycles displayed both sides of their triangles; RealityKit culled their back faces. **84 of 96** leaf faces pointed away from the front. The builder reverses only those 96 appended face windings; it keeps their positions, weights, UVs and Shape Keys. The existing original-body-only normal transfer group prevents the leaves from turning black.

## Phone visual check

The after-flip simulator UI review passed **3/3** targeted neutral, held, three-quarter and side checks. I inspected [neutral](review/phone/neutral.png), [held](review/phone/held.png), [three-quarter held](review/phone/quarter-held.png) and [side held](review/phone/side-held.png) at phone size. The three white leaves remain visible in front and three-quarter views, body colors stay intact, and the eyes close during the hold. The side still exposes a narrow white edge.

## Side-ear source audit

The side image contains **two separate white features**. The large white clump at the near-ear root is visually the same in the v22 baseline and this v5 preview. [Diagnostic front](review/side-source-front.png) and [side](review/side-source-side.png) renders color only the 96 newly appended leaf faces magenta: the new leaves are legible in front, but form just a thin edge on the far ear in side view. The near-ear clump stays white. Four rays through that clump hit inherited body faces 573, 8424, 8376 and 8422, all below the appended face range starting at 14567; see [ray report](review/side-source.json). Rebuild the diagnostic from the repository root:

```sh
blender --python-exit-code 1 -b --python art/forest01/candidates/ear-inner-topology-review-v5/audit_side_ear_v5.py -- art/forest01/candidates/ear-inner-topology-review-v5/ear-inner-v5.blend art/forest01/candidates/ear-inner-topology-review-v5/review/side-source
```

A local 1/3/5 mm recess of the appended leaves toward the ear shell did not visibly improve the far-ear side edge at 900 px and could not change the inherited near-ear clump. This probe was rejected; no asset was replaced. The next art edit should classify and repair the inherited ear-root surface and its atlas directly, then independently refine the far-ear leaf edge. Both need fixed front/side and phone checks.

The [normal-speed action video](review/phone/greet-bow-action.mp4) and [source-frame contact sheet](review/phone/greet-bow-action-contact.png) show neutral, lowering, closed-eye hold and recovery without a leaf disappearing or a black body flash. `review/phone/greet-bow-action-audit.json` is a machine motion diagnostic; the visual judgment comes from the frames. The clip is cropped in time from the simulator recording, with original frame timing preserved. The targeted recording UI test passed **1/1**.

The app's `ForestSpiritGreetBowMainPreview.usdz` now matches this candidate and is excluded from Release in `apps/ios/project.yml`. A separate **body-touch interruption** UI test passed 1/1 and saved the same-run [closed-eye hold](review/interrupt/held-before-touch.png), [after-touch open eyes](review/interrupt/after-touch.png) and [recovered stance](review/interrupt/recovered.png). It also checks that the cancelled bow does not later report its stale completion; the full iOS suite passed **191/191** (`Test-Wildbound-2026.12.06_08-36-07-+0800.xcresult`). Those stills alone could not establish smooth transition timing.

The first [continuous interruption clip](review/interrupt/continuous/before.mp4) exposed an eye pop: the closed-eye atlas became fully open within roughly two recorded frames while the head was still bowed. The Debug preview now applies the existing half-eye atlas during the first 0.12 s after a body touch, then restores the open atlas; the previous reaction's delayed callbacks remain invalidated. In the [new normal-speed clip](review/interrupt/continuous/after.mp4) and [frame-indexed sheet](review/interrupt/continuous/after-contact.png), closed eyes pass through visibly half-open eyes before fully opening as the head rises. The before/after clips are short time crops from separate simulator runs; they are not frame-aligned. This is a **front simulator transition visual pass**, not a device or all-angle art pass.

**This is not production art approval**: the chest still reads flat, the inherited near-ear root and new far-ear leaf edge are rough, and side-angle interruption, physical iPhone visuals, performance and complete D06/D07/D08 acceptance are open. Passing status/UI assertions alone missed the pre-flip leaf failure, so every future ear/surface edit needs a real phone image and a normal-speed playback review.

Repository checks: Python `pytest tests -q` **327/327**, integrations `pytest tests/integrations -v` **84/84**, latest iOS `./script/test.sh` **191/191** (`Test-Wildbound-2026.12.06_09-09-10-+0800.xcresult`), Release simulator build and skill validation passed.
