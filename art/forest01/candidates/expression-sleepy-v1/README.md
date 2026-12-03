# Forest Spirit Sleepy expression candidate

`art/shared/quadruped-companion-motions-v4.json` adds a 91-frame, 30 fps planted `Sleepy` reaction to the eleven v3 clips. It lowers the head and neck, softens the ears and tail, holds, then returns to neutral. The editable source is `forest-spirit-sleepy-split-face-v1.blend` on the current split-face v10 rig; all source images are packed. `forest-spirit-sleepy-split-face-v1-parity.json` compares every frame of the eleven old clips with v3 and reports zero rotation difference. The new clip has 0 paw drift, 0 loop error, 13.34° peak head rotation, 126.8 mm maximum vertex movement, and no vertex below the floor allowance.

`review-open-v1/` holds matched front/side onset, approach, peak, hold and return frames. The animation-only `usd/forest-spirit-sleepy-v1.usdz` passes `usdchecker --arkit`; `usd/bind-audit.json` reports 31 ordered joints and no bind-matrix difference from the shipped main. Six `restTransforms` differ, so runtime playback was checked separately. The exact USDZ is bundled as `ForestSpiritSleepyPreview.usdz` in **Debug only**. The Debug preview closes the existing face texture during the held pose, reopens it on recovery, and checks actual head-joint rotation. Release excludes this resource.

A fresh compile of the checked-in v4 recipe was compared with the selected `.blend` across all twelve clips, including `Sleepy`: maximum rotation difference was 0°.

The targeted iPhone 17 / iOS 26.5 simulator UI test passed 1/1. `simulator-v1/phone-before.png`, `phone-held.png`, `phone-recovered.png` and `sleepy-phone-trimmed.mp4` show the live app at phone size. I inspected the three screenshots and the normal-speed video: eyes visibly close and reopen, the head dips modestly, and the face/body stay intact. This is **a working Debug candidate**, but it reads close to the existing closed-eye comfort response and does not yet establish a distinct D06 `Sleepy` expression or a lying-down D07 rest state. It has no live trigger, no physical-device review, and no production integration.

Full regression: `conda run -n xvideo pytest tests -q` passed **302/302**, `conda run -n xvideo pytest tests/integrations -v` passed **84/84**, and `./script/test.sh` with fresh DerivedData passed **179/179**. The Release simulator app built successfully and contains no `ForestSpiritSleepyPreview.usdz`.

An 8–20° stronger head/neck version with 10° ear fold is preserved as `forest-spirit-sleepy-split-face-v2.blend` and `review-open-v2/`. It passes the same planted/loop gates but exposes dark triangular gaps at the left ear and neck in fixed front/side peak renders; **visual reject**. Do not increase amplitude on the same weights merely to make the phone motion larger. Repair the ear/neck skin and separate a sleepy eye state from the comfort close before promoting this expression.

Rebuild the selected source from the repository root:

```bash
blender --python-exit-code 1 -b --python script/compile-pet-motions.py -- \
  art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend \
  art/forest01/motion-profile-v1.json \
  art/shared/quadruped-companion-motions-v4.json \
  art/forest01/candidates/expression-sleepy-v1/forest-spirit-sleepy-split-face-v1.blend
```

Run `script/render-pet-motion-review.py` with `Sleepy` as its final argument to render only this clip. The recipe is reusable; another pet must map the channels to its own rig, inspect its own skin, and decide whether the emotion reads at phone size.
