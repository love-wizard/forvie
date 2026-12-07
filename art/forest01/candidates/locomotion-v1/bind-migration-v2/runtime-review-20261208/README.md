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
| Head and ear touch | Passing isolated UI tests | **Untested visually on v13:** no peak pose or continuous phone clip was captured. |

The run video was recorded from the foreground simulator after launching the copied Debug App with `-forestSpiritV13RunPreview -forestSpiritV13RunAutoStart`. `script/audit-phone-motion-video.py` produced the frame-index sheet using crop `(90, 820, 810, 1770)`, source frames `[150, 700)`, and stride 25. Do not promote this v13 candidate to the App merely because the bind and UI checks pass. Investigate why RealityKit shows a nearly fixed skinned pose while the animation is nominally playing; then repeat the continuous phone review and the device gate.

## Main-scene cross-check

The Debug run preview is a misleading visual control: the original v10 model with its known-working v10 walk and ear-flick clips also looked nearly static there. I therefore used an isolated copy of the actual `RealityPetView` main scene, added a temporary launch flag to start `playPreview(.walkLoop)` after loading, and recorded the same iPhone 17 side camera. None of these diagnostic code or asset swaps were made in the repository App.

| Main model | Walk clip | Phone-side result |
| --- | --- | --- |
| Shipped v10 | Shipped `WalkLoop_v6_baked` | Visible body and limb movement. See `v10-main-v10-walk-side-sheet.jpg`. |
| Split-face v13 | Shipped `WalkLoop_v6_baked` | Visible leg movement in the main scene. See `v13-main-v10-walk-side-frames.jpg`. This cross-check shows that the v13 skinned mesh can respond to an action in RealityKit. |
| Split-face v13 | Candidate `WalkLoop_v7_prototype` | The new clip loads and produces small pose changes, but the leg travel is much less readable at phone size. See `v13-main-v7-walk-side-frames.jpg`. It fails the walk visual gate. |

The v13/v7 exported action passed `usdchecker --arkit` and the 31-joint bind audit; the App bundle contained the expected main and action SHA-256 values. Its recipe moves each paw horizontally by only about 0.03–0.04 m at the sampled apex, which is consistent with the small visible stride. This cross-check rules out a completely inert v13 skin, but it does **not** establish that the run or jump clips render correctly. Recheck those in the actual main scene, then rebuild a clearly readable gait before production integration. The frame sheets are diagnostic samples, not complete action approval.
