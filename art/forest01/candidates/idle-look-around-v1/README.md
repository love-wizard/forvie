# Forest Spirit idle look-around v1

Status: **integrated simulator-accepted ambient clip**. It replaces the old `HeadShake` slot in the idle rotation; the old clip remains a Debug comparison and is excluded from Release. This hand-authored action uses the shipped v10 skinned mother, not UniMate output. Physical iPhone, ten-minute frame-time and touch-interruption reviews remain open.

## Motion and source

`look-around-recipe-v1.json` drives a 121-frame, 30 fps planted action: short left notice and hold, a crossing turn, right hold, and a neutral settle. `look-around-v1.blend` is the editable result; `look-around-v1.json` records 31 bones, 14,958 triangles, zero planted-paw drift, zero loop seam, and at most about 17.3 degrees on the head. The action-only `ForestSpiritLookAroundV1.usdz` is in the iOS asset bundle. `look-around-v1-bind.json` records matching joint order and zero changed bind matrices against the shipped main character; `usdchecker --arkit` passed. `tests/test_look_around_pipeline.py` rebuilds the action and compares its animation values with the bundled package.

Build from the repository root:

```sh
script/build-pet-motions.sh \
  art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend \
  art/forest01/motion-profile-v1.json \
  art/forest01/candidates/idle-look-around-v1/look-around-recipe-v1.json \
  /tmp/forest-look-around-rebuild.blend /tmp/forest-look-around-rebuild-review
blender -b --python-exit-code 1 --python script/export-pet-action-only.py -- \
  /tmp/forest-look-around-rebuild.blend WB_FS_v1.0_LookAroundV1 \
  /tmp/forest-look-around-rebuild.usdc
python3 script/repackage-pet-action-usdz.py \
  /tmp/forest-look-around-rebuild.usdc \
  apps/ios/WildboundApp/Assets/ForestSpiritBodyTapAck.usdz \
  /tmp/forest-look-around-rebuild.usdz
```

## Visual and runtime decision

`review-v1/` contains fixed front, side and three-quarter onset, left, crossing, right and recovered frames. `threequarter-offline.mp4` is the complete 30 fps source review. I compared neutral and both held directions in those views; paws stay planted and no new dark skin tear appeared. At the right turn, the far ear and antler overlap slightly in side view, but the face and near ear stay legible.

The Debug preview was tested at front, quarter and side phone yaw; all three targeted UI tests passed. The screenshots and normal-speed quarter/side clips are in `phone-review/`. The front UI test's “right gaze” attachment was captured after the actual peak and looks nearly neutral; **its passing joint assertion is not the visual evidence**. `quarter-action.mp4`, `side-action.mp4`, and the companion sheets show the continuous left → right → neutral sequence. The right peak is visible at phone size in `quarter-right-peak.png`; no black body patch or detached ear is visible. The production ambient test `testAmbientLookAroundUsesProductionClipAndRecovers` then loaded the bundled clip without a preview button, observed head motion and idle recovery; `integrated-ambient-turning.png` and `integrated-ambient-recovered.png` are its screenshots. This passes the simulator appearance and ambient wiring gates at reviewed angles, not real-device quality.

The idle scheduler plays `Nod` once and `LookAroundV1` twice per three ambient reactions, waits at least 18 seconds before the first, and reschedules after each completes. Touch reactions use the existing interruption path. Verify a real interruption and Reduce Motion on device before treating the overall D07/D08 set as complete.
