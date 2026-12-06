# Forest Spirit listening expression studies

`ListenExpressiveV3` tests a sound-directed ear beat on the shared 31-bone rig. It reduces the previous curious-looking head roll, keeps the paws planted, pitches both ears forward, and turns both ear roots toward one side. The recipe is reproducible with:

```bash
python3 art/forest01/candidates/expression-listen-v1/build_listen_recipe.py art/shared/quadruped-companion-motions-v3.json art/forest01/candidates/expression-listen-v1/listen-expressive-v3-recipe.json --targeted-ears
script/build-pet-motions.sh art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend art/forest01/motion-profile-v1.json art/forest01/candidates/expression-listen-v1/listen-expressive-v3-recipe.json art/forest01/candidates/expression-listen-v1/listen-expressive-v3.blend art/forest01/candidates/expression-listen-v1/review-v3
```

The compiler reports 14,958 triangles, 31 bones, 0 m planted-paw drift, 0° loop seam, and about 31° at each ear root. I inspected matching neutral and held frames in `review-v3/front`, `side`, and `threequarter` at full-character framing. The pose stays structurally intact, but the ear silhouette changes too little to read as aiming at a sound source. The eye line also remains neutral. **Visual reject:** this is a diagnostic candidate, not a D06 Listening expression or an app asset.

The v1 and v2 studies show that head tilt plus asymmetrical ears reads as generic curiosity. V3 establishes that increasing ear-root yaw alone does not solve that meaning. The next attempt needs a visible ear-cup orientation and a coordinated gaze hold, with neutral/peak/return reviewed at phone size before export. Keep the approved neutral face and ear silhouette intact at zero weight.
