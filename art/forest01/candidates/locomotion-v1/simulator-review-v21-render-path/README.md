# Forest Spirit v21: renderer path isolation (2026-12-08)

The matched 31-joint v21 run has 25 distinct USD pose samples at 30 fps. Its
animation-only stage and the main USDZ match in joint order and rest pose, but
the non-AR RealityKit Debug preview does not sustain visible running. These
probes were **not** promoted into the app.

| Probe | Screen evidence | Result |
| --- | --- | --- |
| Write all 25 poses to one `ModelEntity.jointTransforms` at 30 Hz, with the idle playback stopped | `manual-run-frames.png`; the UI test loaded all poses | The first few drawn frames change; the subsequent phone frames hold one silhouette. |
| Pre-pose 25 clones, switch `isEnabled` at 30 Hz | `frame-tick-150.png` and `frame-tick-300.png` | The UI frame index advanced from 7 to 15 and tick count from 150 to 300, while the visible pet stayed in the same stance. |
| Bake frames 1 and 13 into separate **static meshes** in one 4.6 MB ARKit-valid USDZ, alternate visibility at 2.5 Hz and move the whole parent entity left/right | `static-mesh-steady-phone.mp4`, `static-mesh-steady-frames.png` | The first seconds visibly alternate; the subsequent foreground recording holds one pose and screen position despite the UI counter advancing. |

The static mesh probe is independent of skeletal skinning. It narrows this
failure to scene presentation/redraw in the current iOS 26.5 simulator's
`ARView(cameraMode: .nonAR, automaticallyConfigureSession: false)` preview,
or its interaction with the recorder. It does **not** prove a general
RealityKit defect or that a physical iPhone fails in the same way. A passing
UI status check is not a visual motion check. The source's pose variation
rules out an empty exported action as the cause of this specific held-screen
symptom. This probe does not assess UniMate's generation quality.

Reproduce the static mesh export with:

```bash
blender -b --python-exit-code 1 --python script/export-pet-mesh-sequence.py -- \
  art/forest01/candidates/locomotion-v1/run-fold-v21-baked.blend \
  /tmp/forest-run-two.usdz 1,13
usdchecker --arkit /tmp/forest-run-two.usdz
```

The `.blend` is a local review source ignored by Git. For the next acceptance
step, run the same foreground preview on a physical iPhone and compare a
steady-state recording. If it also freezes, test a different iOS 3D renderer
with the same two static mesh frames before rebuilding actions or integrating
more expression and interaction clips. Keep every candidate outside Release
until a normal-speed visual cycle and performance pass.
