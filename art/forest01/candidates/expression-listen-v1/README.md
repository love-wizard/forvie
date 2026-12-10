# Forest Spirit listening expression studies

The later bilateral review and its visual hold are in [BIDIRECTIONAL.md](BIDIRECTIONAL.md).

`ListenExpressiveV3` tests a sound-directed ear beat on the shared 31-bone rig. It reduces the previous curious-looking head roll, keeps the paws planted, pitches both ears forward, and turns both ear roots toward one side. The recipe is reproducible with:

```bash
python3 art/forest01/candidates/expression-listen-v1/build_listen_recipe.py art/shared/quadruped-companion-motions-v3.json art/forest01/candidates/expression-listen-v1/listen-expressive-v3-recipe.json --targeted-ears
script/build-pet-motions.sh art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend art/forest01/motion-profile-v1.json art/forest01/candidates/expression-listen-v1/listen-expressive-v3-recipe.json art/forest01/candidates/expression-listen-v1/listen-expressive-v3.blend art/forest01/candidates/expression-listen-v1/review-v3
```

The compiler reports 14,958 triangles, 31 bones, 0 m planted-paw drift, 0° loop seam, and about 31° at each ear root. I inspected matching neutral and held frames in `review-v3/front`, `side`, and `threequarter` at full-character framing. The pose stays structurally intact, but the ear silhouette changes too little to read as aiming at a sound source. The eye line also remains neutral. **Visual reject:** this is a diagnostic candidate, not a D06 Listening expression or an app asset.

The v1 and v2 studies show that head tilt plus asymmetrical ears reads as generic curiosity. V3 establishes that increasing ear-root yaw alone does not solve that meaning. The next attempt needs a visible ear-cup orientation and a coordinated gaze hold, with neutral/peak/return reviewed at phone size before export. Keep the approved neutral face and ear silhouette intact at zero weight.

## ListenDirectionV7 — Debug phone candidate (2026-12-07)

V4 turned toward the wrong side in the front camera; v5 reversed the yaw; v6 extended the gaze hold. V7 adds a short two-ear recoil from the already reviewed EarTouch direction, then turns the head and ear cups toward one sound source. Unlike `CuriousLook`, the held head has no roll. Rebuild the exact recipe and editable source with:

```bash
python3 art/forest01/candidates/expression-listen-v1/build_listen_direction_probe.py art/shared/quadruped-companion-motions-v3.json art/forest01/candidates/expression-listen-v1/listen-direction-v7-recipe.json
script/build-pet-motions.sh art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend art/forest01/motion-profile-v1.json art/forest01/candidates/expression-listen-v1/listen-direction-v7-recipe.json art/forest01/candidates/expression-listen-v1/listen-direction-v7.blend art/forest01/candidates/expression-listen-v1/review-v7
```

The saved compiler report records 14,958 triangles, 31 bones, 0 m planted-paw drift and a neutral first/last frame. `listen-direction-v7-bind.json` records the 31-joint binding comparison; `usdchecker --arkit` passed. `listen-direction-v7-contact.png` and `listen-direction-v7-threequarter.mp4` are fixed-camera Blender review. `phone-review-v7/` contains before, held and recovered **iPhone 17 simulator** frames at front, 3/4 and side, plus a front normal-speed recording. The three UI tests assert actual head rotation and recovery; I inspected the pictures and recording myself. The head turn is legible at phone size and the neutral face returns without a newly visible tear. The initial ear recoil is still subtle at normal phone size. This is a **Debug-only candidate**, not a complete D06 facial expression or a released interaction. Do not infer that the sound source is tracked by the app: the current preview is a fixed-direction authoring sample. Real-device and interruption checks are still open.
