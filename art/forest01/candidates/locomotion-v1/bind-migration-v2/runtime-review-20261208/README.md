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
