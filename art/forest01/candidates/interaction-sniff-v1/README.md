# Forest Spirit sniff study — visual reject

This editable study uses the selected v10 chest-safe mother asset, its 31-bone
rig and 14,958-triangle mesh. `sniff-recipe-v1.json` supplies an attentive lift,
two downward head dips and recovery. `build_sniff_neck_drop.py` adds a planted
neck translation of 55 mm at the first dip and 75 mm at the second. The
structural reports record zero paw drift, no extra floor penetration and a
neutral return. No UniMate weights or outputs are used.

I inspected the [30 fps three-quarter sequence](sniff-v2-threequarter.mp4)
and matched [front](review-v2/front/Sniff/frame-055.png),
[side](review-v2/side/Sniff/frame-055.png) and
[three-quarter](review-v2/threequarter/Sniff/frame-055.png) peak frames against
the [neutral](review-v2/threequarter/Sniff/frame-001.png). The first sign of
pitch in the rig was opposite the intended direction and raised the muzzle;
after correction, the nose moves down but remains well above the paws. The
two held beats read as a head bow or nod, without a visible nasal or scent
search action at a phone-sized character scale in the offline render. **The Sniff semantic visual
gate fails.** This clip is not exported to RealityKit, mapped as ready for an
outing, or included in the App.

The next sniff pass needs a nose-level signal and a search path that is
distinct from CuriousLook and a simple bow. Check the downward neck skin and
all four paws again after changing the rig. Do not infer a finished sniff
from an action name, head rotation or a structurally green report.

Rebuild from the repository root:

```sh
script/build-pet-motions.sh \
  art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend \
  art/forest01/motion-profile-v1.json \
  art/forest01/candidates/interaction-sniff-v1/sniff-recipe-v1.json \
  art/forest01/candidates/interaction-sniff-v1/sniff-v1.blend \
  art/forest01/candidates/interaction-sniff-v1/review-v1
blender --python-exit-code 1 -b \
  --python art/forest01/candidates/interaction-sniff-v1/build_sniff_neck_drop.py -- \
  art/forest01/candidates/interaction-sniff-v1/sniff-v1.blend \
  art/forest01/candidates/interaction-sniff-v1/sniff-v2.blend
blender --python-exit-code 1 -b --python script/render-pet-motion-review.py -- \
  art/forest01/candidates/interaction-sniff-v1/sniff-v2.blend \
  art/forest01/motion-profile-v1.json \
  art/forest01/candidates/interaction-sniff-v1/sniff-recipe-v1.json \
  art/forest01/candidates/interaction-sniff-v1/review-v2 \
  --views=front,side,threequarter
```
