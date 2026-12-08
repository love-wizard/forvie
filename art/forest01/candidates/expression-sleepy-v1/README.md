# Forest Spirit Sleepy expression candidate

`art/shared/quadruped-companion-motions-v4.json` adds a 91-frame, 30 fps planted `Sleepy` reaction to the eleven v3 clips. It lowers the head and neck, softens the ears and tail, holds, then returns to neutral. The editable source is `forest-spirit-sleepy-split-face-v1.blend` on the current split-face v10 rig; all source images are packed. `forest-spirit-sleepy-split-face-v1-parity.json` compares every frame of the eleven old clips with v3 and reports zero rotation difference. The new clip has 0 paw drift, 0 loop error, 13.34° peak head rotation, 126.8 mm maximum vertex movement, and no vertex below the floor allowance.

`review-open-v1/` holds matched front/side onset, approach, peak, hold and return frames. The animation-only `usd/forest-spirit-sleepy-v1.usdz` passes `usdchecker --arkit`; `usd/bind-audit.json` reports 31 ordered joints and no bind-matrix difference from the shipped main. Six `restTransforms` differ, so runtime playback was checked separately. The exact USDZ is bundled as `ForestSpiritSleepyPreview.usdz` in **Debug only**. The Debug preview closes the existing face texture during the held pose, reopens it on recovery, and checks actual head-joint rotation. Release excludes this resource.

A fresh compile of the checked-in v4 recipe was compared with the selected `.blend` across all twelve clips, including `Sleepy`: maximum rotation difference was 0°.

The targeted iPhone 17 / iOS 26.5 simulator UI test passed 1/1. `simulator-v1/phone-before.png`, `phone-held.png`, `phone-recovered.png` and `sleepy-phone-trimmed.mp4` show the live app at phone size. I inspected the three screenshots and the normal-speed video: eyes visibly close and reopen, the head dips modestly, and the face/body stay intact. This is **a working Debug candidate**, but it reads close to the existing closed-eye comfort response and does not yet establish a distinct D06 `Sleepy` expression or a lying-down D07 rest state. It has no live trigger, no physical-device review, and no production integration.

Full regression: `conda run -n xvideo pytest tests -q` passed **302/302**, `conda run -n xvideo pytest tests/integrations -v` passed **84/84**, and `./script/test.sh` with fresh DerivedData passed **179/179**. The Release simulator app built successfully and contains no `ForestSpiritSleepyPreview.usdz`.

An 8–20° stronger head/neck version with 10° ear fold is preserved as `forest-spirit-sleepy-split-face-v2.blend` and `review-open-v2/`. It passes the same planted/loop gates but exposes dark triangular gaps at the left ear and neck in fixed front/side peak renders; **visual reject**. Do not increase amplitude on the same weights merely to make the phone motion larger. Repair the ear/neck skin and separate a sleepy eye state from the comfort close before promoting this expression.

A third diagnostic, `sleepy-breathing-v3-recipe.json` plus `forest-spirit-sleepy-split-face-v3.blend` and `review-open-v3/`, caps ear fold at the safe v1 value while trying 8° neck / 18° head pitch and a two-cycle, 2° held nod. The compiler again reports zero paw drift and loop error. I compared its fixed front and side frames 32 and 45 against v1: the small hold movement is barely legible at this framing, and the stronger pose still does not supply a distinct sleepy eye shape. **Visual reject for D06**; it was not exported to the app. Keep its editable source as evidence, but prioritize a separate half-lid state over more pitch-key tuning.

`ForestSpiritFaceHalfSleepyPreview.png` is an exact copy of the previously generated `expression-eye-v1/half-eye-3d-v3.png`, using the same UV atlas as the shipped face and closed-eye texture. The Debug `Sleepy` preview now holds this half-eye state instead of the shared comfort close. The targeted iPhone simulator test passed 1/1; `simulator-half-v1/phone-before.png`, `phone-held.png`, `phone-recovered.png` and the normal-speed `sleepy-half-phone-trimmed.mp4` show the material state and head motion in the actual app. I inspected the three phone captures and sampled the recording: amber iris remains visible beneath a lowered upper lid, so the held face is clearly different from the earlier full-close comfort frame. No body/ear black-out or failure to recover appeared in the captured test frames. The narrow gaze can still read as focused rather than tired, the closeup has a hard painted lid edge, and the ears do not visibly droop; **this remains a Debug visual candidate**, pending a revised lid/ear design and a physical device. The Release simulator bundle excludes both Sleepy preview resources.

Fixed-yaw phone checks are now in `simulator-quarter-fixed-v1/` and `simulator-side-v1/`, each with neutral, held and recovered screenshots from a passing targeted UI test. Debug launch flags set the initial yaw to `frontYaw + 0.40` or `frontYaw + 1.05` radians before playback. A gesture-turned probe was discarded because the gesture triggered look-back and changed the pose between screenshots; it was not valid matched-angle evidence. I inspected the corrected front, quarter and side captures: the half iris remains visible and recovery works at all three angles, with no large black render regions or new silhouette tears. In side view the upper painted edge is abrupt and both ears still stand alert, so the emotion can read as focused rather than tired. **D06 Sleepy remains visually unaccepted for production**, despite the passing renderer and UI state checks. Redesign the lid edge and drooping ear silhouette before promotion.

After the fixed-angle checks, the full local iOS suite passed **181/181**. The previous pushed commit `296909b` passed remote iOS, Backend and Godot CI. An earlier remote iOS run for `92cf079` failed two older UI tests (v13 full-jump probe timeout and a history-switch tap); those failures did not recur in the later remote run or this local suite.

After this Debug change, the full Python suite passed **303/303**, integrations passed **84/84**, the fresh full iOS suite passed **179/179**, and skill validation passed. The targeted Python resource/recipe test passed **3/3** after the half-eye bundle was added.

Rebuild the selected source from the repository root:

```bash
blender --python-exit-code 1 -b --python script/compile-pet-motions.py -- \
  art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend \
  art/forest01/motion-profile-v1.json \
  art/shared/quadruped-companion-motions-v4.json \
  art/forest01/candidates/expression-sleepy-v1/forest-spirit-sleepy-split-face-v1.blend
```

Run `script/render-pet-motion-review.py` with `Sleepy` as its final argument to render only this clip. The recipe is reusable; another pet must map the channels to its own rig, inspect its own skin, and decide whether the emotion reads at phone size.

## Ear silhouette diagnostics (v4/v5, rejected)

`sleepy-ear-tip-v4-recipe.json` adds a 24° ear-tip fold; `sleepy-ear-root-v5-recipe.json` instead drives the bases to 16° with 9.6° tips. Both preserve the eleven prior clip rows and compile to editable, packed `forest-spirit-sleepy-split-face-v4/v5.blend` sources. Their reports show zero paw drift and loop error, but the matched `review-open-v4/` and `review-open-v5/` front/side frames show an unnatural forward ear spike. The dark lit wedge is more prominent in v5. **Both are visual rejects and neither was exported to the App.**

`review-emission-v4/` repeats v4 with the same camera and frames using `--unlit`. The dark wedge disappears in this diagnostic. A separate evaluated-ear mesh audit found no collapsed or reversed triangles among 1,650 ear-weighted faces at the held frame, and first-hit ray samples used the expected green body texture. This narrows the defect to pose-dependent shading or self-shadow rather than an absent mesh or dark source texel; the precise lighting mechanism is not yet established. The spike remains unacceptable even unlit. Stop searching larger ear rotations on this skin; revise ear topology/weights, light response and the half-lid edge before another phone preview.

A final bounded axis check used the v5 recipe's 13° head pitch, set forward ear droop to zero, and raised the bilateral side-fold channel from 2° to 12° at frames 32–68. It compiled with the same structural gates, but `sleepy-sidefold-v6-rejected-sheet.jpg` shows a black wedge in the front ear and no natural drooping silhouette at three-quarter view. **Offline visual reject; no USDZ or phone build.** The temporary recipe and `.blend` were discarded. This rules out a simple rotation-axis substitution on the current ear skin; repair the visible ear surface and weights before another animation pass.

Reproduce the lighting comparison from the repository root:

```bash
blender --python-exit-code 1 -b --python script/render-pet-motion-review.py -- \
  art/forest01/candidates/expression-sleepy-v1/forest-spirit-sleepy-split-face-v4.blend \
  art/forest01/motion-profile-v1.json \
  art/forest01/candidates/expression-sleepy-v1/sleepy-ear-tip-v4-recipe.json \
  art/forest01/candidates/expression-sleepy-v1/review-emission-v4 Sleepy --unlit
```
