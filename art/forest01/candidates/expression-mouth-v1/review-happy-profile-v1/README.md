# Happy profile v1 — visual reject

This is one bounded attempt to make the existing smile readable from the side. It is **not** a D06 Happy expression or an App resource. The editable `happy-profile-v1.blend` retains the approved neutral mesh, 31 bones, 14,958 triangles and matched seams. Its `HappyCheek` Shape Key moves visible cheek vertices by up to 32.4 mm; the mouth texture adds a narrow side-corner mark. The front and side phone-framed neutral/peak renders are in `phone/`.

At phone size the front peak still reads mainly as the existing closed-eye comfort face. The profile cheek is slightly fuller, but the mouth corner remains too small and does not read as a separate smile. Increasing the old cheek displacement and painting another segment on the mouth panel therefore failed the semantic visual gate. Do not export or integrate this candidate.

`mouth-side-visible-v1.json` is a side-view first-hit audit over the actual neutral source. Of 327 hit samples, 205 hit the eye/cheek face panel, 84 the extracted mouth panel, and 38 the body. At x=0.35 m, the first visible surface changes from the mouth panel at z=0.09 m to the face panel at z=0.11 m. The front-oriented mouth texture cannot carry the whole profile corner across this material and mesh boundary. The next facial asset needs a continuous, side-visible mouth-and-cheek region with a real lip boundary; audit neutral face parity before animating it.

Rebuild the study from the repository root:

```sh
blender -b --python-exit-code 1 --python art/forest01/candidates/expression-mouth-v1/bake_mouth_smile_probe.py -- \
  art/forest01/candidates/expression-mouth-v1/mouth-panel-smile-v1.blend \
  /tmp/happy-side-corner.blend --bold-smile --surface-facing-smile --side-corner
blender -b --python-exit-code 1 --python art/forest01/candidates/expression-mouth-v1/build_happy_cheek_eye_probe.py -- \
  /tmp/happy-side-corner.blend /tmp/happy-profile.blend --profile-puff
blender -b --python-exit-code 1 --python script/audit-pet-visible-surface.py -- \
  art/forest01/candidates/expression-mouth-v1/mouth-panel-neutral-v2-extract.blend \
  art/forest01/candidates/expression-mouth-v1/mouth-side-visible-grid-v1.json \
  /tmp/mouth-side-visible.json
```
