# Forest Spirit connected face base v1

**Status: editable neutral substrate only. No D06 expression accepted.** This candidate joins the production-shaped body, cheek/eye and extracted mouth surfaces into one skinned, watertight mesh. It does not add an open lip or a smile and is not an App resource.

## Evidence

- 7,323 welded vertices, 14,958 triangles, 31 bones and three material slots; zero boundary and nonmanifold edges.
- The 72 welded duplicate vertices had identical `Breathe` positions and skin weights. Five evaluated idle frames differ from the three-mesh source by at most 2.98e-8 m.
- Front and side neutral phone renders differ from the source by at most one 8-bit RGB level per channel, with no pixel changing by more than three levels. The reviewed frames are [front](phone-front-neutral.png) and [side](phone-side-neutral.png).
- The review USDZ passed `usdchecker --arkit`; its 31 joint names/order and all bind/rest matrices match the shipped Forest Spirit USDZ. The USDZ is a structural export check, not a released expression asset.

## Rebuild

```sh
blender -b --python-exit-code 1 --python art/forest01/candidates/expression-mouth-v1/build_connected_face_base.py -- art/forest01/candidates/expression-mouth-v1/mouth-panel-neutral-v2-extract.blend art/forest01/candidates/expression-mouth-v1/review-connected-face-base-v1/connected-face-base-v1.blend
blender -b --python-exit-code 1 --python art/forest01/candidates/expression-mouth-v1/compare_connected_face_deformation.py -- art/forest01/candidates/expression-mouth-v1/mouth-panel-neutral-v2-extract.blend art/forest01/candidates/expression-mouth-v1/review-connected-face-base-v1/connected-face-base-v1.blend art/forest01/candidates/expression-mouth-v1/review-connected-face-base-v1/deformation-parity.json
```

Next: cut a lip loop and cavity on this connected visible surface, then reject or accept it at front, side, three-quarter and full phone size through neutral → expression → recovery. Keep this neutral base available as the parity reference.
