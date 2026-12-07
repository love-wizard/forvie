# Isolated v13 RealityKit review — 2026-12-08

The current App resources were not changed. A temporary copy of `apps/ios` received `forest-spirit-v13-split-face.usdz` as `ForestSpirit.usdz` and all 19 clips from `bind-migration-v1/migration-manifest.json`. Its Debug run/jump preview mains were also replaced with that same split-face main. SHA-256 of the built App's `ForestSpirit.usdz` matched the candidate (`20f4b97216d3f1235b251b268af372fc92cb60d8ed093583422f0edf58b82203`). The test target was an iPhone 17 / iOS 26.5 simulator.

Two isolated XCTest runs passed **4/4** and **5/5**. They exercised manual and automatic blink, head tap, body stroke, held petting face, ear-tip touch, run loading, jump root motion and jump apex joint motion. The UI test statuses prove that resources loaded and the expected state callbacks ran; they do not approve the rendered movement.

## Visual decisions

| Gate | Evidence | Decision |
| --- | --- | --- |
| Split-face neutral and held comfort | `petting-closed.png`, `petting-recovered.png` | **Pass in simulator:** closed eyelids are visible; body/face textures remain correctly assigned; open face returns. |
| Run loop | `run-phone.mp4`, `run-sheet.jpg`, `run-audit.json` | **Fail:** 22 sampled frames across source frames 150–675 stay near one foreleg-raised pose. Centroid-aligned adjacent silhouette change p90 is 0.00655 and maximum centroid travel is 2.98 px. The action is not a readable run despite the passing playback UI test. |
| Body stroke | The action screenshot and recovered screenshot in the isolated result bundle | **Not accepted:** the phone-size tail response is visually subtle; the test proves the callback, not the intended visible reaction. |
| Jump | `jump-recovered.png` and the passing root/apex UI tests | **Untested visually:** the saved screenshot is after idle recovery, so it does not prove flight or landing. |
| Head and ear touch | Passing initial isolated UI tests | **At this initial gate:** no peak pose or continuous phone clip was captured. The current v4 ear touch received a later separate review below. |

The run video was recorded from the foreground simulator after launching the copied Debug App with `-forestSpiritV13RunPreview -forestSpiritV13RunAutoStart`. `script/audit-phone-motion-video.py` produced the frame-index sheet using crop `(90, 820, 810, 1770)`, source frames `[150, 700)`, and stride 25. Do not promote this v13 candidate to the App merely because the bind and UI checks pass. Investigate why RealityKit shows a nearly fixed skinned pose while the animation is nominally playing; then repeat the continuous phone review and the device gate.

## Main-scene cross-check

The Debug run preview is a misleading visual control: the original v10 model with its known-working v10 walk and ear-flick clips also looked nearly static there. I therefore used an isolated copy of the actual `RealityPetView` main scene, added a temporary launch flag to start `playPreview(.walkLoop)` after loading, and recorded the same iPhone 17 side camera. None of these diagnostic code or asset swaps were made in the repository App.

| Main model | Walk clip | Phone-side result |
| --- | --- | --- |
| Shipped v10 | Shipped `WalkLoop_v6_baked` | Visible body and limb movement. See `v10-main-v10-walk-side-sheet.jpg`. |
| Split-face v13 | Shipped `WalkLoop_v6_baked` | Visible leg movement in the main scene. See `v13-main-v10-walk-side-frames.jpg`. This cross-check shows that the v13 skinned mesh can respond to an action in RealityKit. |
| Split-face v13 | Candidate `WalkLoop_v7_prototype` | The new clip loads and produces small pose changes, but the leg travel is much less readable at phone size. See `v13-main-v7-walk-side-frames.jpg`. It fails the walk visual gate. |

The v13/v7 exported action passed `usdchecker --arkit` and the 31-joint bind audit; the App bundle contained the expected main and action SHA-256 values. Its recipe moves each paw horizontally by only about 0.03–0.04 m at the sampled apex, which is consistent with the small visible stride. This cross-check rules out a completely inert v13 skin, but it does **not** establish that the run or jump clips render correctly. Recheck those in the actual main scene, then rebuild a clearly readable gait before production integration. The frame sheets are diagnostic samples, not complete action approval.

## Run and jump in the actual main scene

The same isolated App copy was then loaded with the split-face v13 main and each v13 action. A temporary Debug launch path auto-played the chosen action in `RealityPetView`; the repository App was not modified. The sheets show approximately 0.15-second simulator screenshots through action start, peak and idle recovery, not a 30 fps recording or a physical-device result.

| Action | Main-scene visual observation | Decision |
| --- | --- | --- |
| Run v21 (`ForestSpiritRunBoundPreview.usdz`) | `v13-main-run-v21-side-frames.jpg` shows repeated tuck, flight and extension instead of the almost frozen Debug-preview pose. | **Visible motion confirmed.** Rhythm, contact, start/stop and full-speed phone review still open; do not count as a production run. |
| Directional jump v9 | `v13-main-directional-jump-v9-side-frames.jpg` shows the character leaving the right edge during the 0.48 m root travel. The diagnostic repeated the one-shot twice and reset it to idle. | **Framing/continuity fail** in this fixed-camera scene. A production directional leap needs camera or root-motion landing handling. |
| In-place jump v10, one shot | `v13-main-jump-inplace-v10-one-shot-frames.jpg` shows preparation, airborne extension, foreleg recovery and a stationary idle return within the frame. `v13-main-jump-inplace-v10-front-frames.jpg` and `v13-main-jump-inplace-v10-quarter-frames.jpg` show the airborne pose and idle return from two more camera angles. The built App action hash matched the candidate (`76608a850e6a40e732f9e0b7efc454d9506cf2ede85c35e3d81bd772fa798d74`). | **Simulator three-view visibility pass.** Full-speed playback, interruptions and device behavior remain open before App promotion. |

The v10 source is `../../jump-inplace-v10.blend`, generated by `../../build_directional_jump.py` with `v10-inplace`; its action-only package is `../../jump-inplace-v10.usdz`. The recipe removes root travel but preserves every airborne paw offset relative to the body. Its 36-frame report has zero root advance, maximum wrist IK error 0.0121 mm, no floor penetration and maximum bake deformation error 0.00055 mm. `usdchecker --arkit` passes and the v13 split-face main has the same 31 joint paths and bind matrices. The Debug review used the existing action-preview asset slot and a temporary one-shot player; it does not imply the production App has a jump trigger.

After adding the source recipe and review evidence, `conda run -n xvideo pytest tests -q` passed **356/356**, `pytest tests/integrations -v` passed **84/84**, and `./script/test.sh` passed **201/201** on iPhone 17 / iOS 26.5 Simulator (`Test-Wildbound-2026.12.08_05-45-03-+0800.xcresult`). These suites verify repository regression behavior; the v10 jump was exercised in the isolated App copy and remains outside production assets.

## Complete v13 resource-set regression

After the current EarTouch v4 migration, the isolated App was rebuilt with the v13 split-face main and **all 19 current migrated actions** from `../migration-manifest-v2.json`. The built bundle hashes were checked against the candidate files (`bundle-hashes-v13.json`). This full resource-set run is a stronger gate than the earlier focused tests above. The production App was not changed.

The iPhone 17 / iOS 26.5 Simulator run `Test-Wildbound-2026.12.08_06-17-24-+0800.xcresult` passed **193/201**. The eight failures were BackPat eye closure, CuriousLook head movement, automatic blink, Lift paw fold/unfold, petting eye closure, and three Sleepy half-eye/head-movement checks. Rerunning exactly those eight cases in `Test-Wildbound-2026.12.08_06-34-17-+0800.xcresult` passed **0/8**; these are repeatable migration regressions. The shipped v10 resource set passed **201/201** in the prior formal run. The current v13 set therefore **fails App integration**.

The failed status checks point to two investigation paths: face texture initialization/switching for the eye reactions, and sampled joint-angle thresholds for CuriousLook, Lift and Sleepy. These are hypotheses, not confirmed root causes. Check actual rendered peak poses and RealityKit material/joint values before changing production code or accepting the migration. The earlier focused blink/petting passes are superseded for release decisions by this full resource-set result.

## Current ear-touch migration

The shipped 43-frame EarTouch v4 was retargeted from its editable Blender source to the v13 skeleton. The built isolated App contained the candidate hash `85bf32ad1a656187caba875fdd17286a3d76fe6efea395ebcfaba5ad6e545ac9`. `testEarTipTapMovesEarsAndReturnsToIdle` passed **1/1** with this package. A temporary test attachment at approximately 0.35 seconds after the tap gave the three-frame phone crop `v13-ear-touch-v4-before-peak-recovered.jpg`: the touched ear visibly rotates, the face remains correctly textured, and the ear returns after the reaction. The targeted result bundle was `Test-Wildbound-2026.12.08_06-09-59-+0800.xcresult`. This is a front-view simulator touch pass; opposite-ear targeting, turn angles, interruption, full-speed video and physical-device feel remain open. The production App still contains its v10 main and original EarTouch package.
