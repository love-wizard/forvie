# Bidirectional Listening v1 — editable review baseline

`build_listen_bidirectional.py` mirrors V7's head/neck yaw and ear-cup aim, then swaps the left/right ear-flick channels **and reverses their bone-space X coefficients**. Swapping scalar keys alone would not mirror the differently signed ear channels. `listen-bidirectional-v1.blend` contains editable 79-frame `ListenDirectionLeftV1` and `ListenDirectionRightV1` actions on the shared 31-bone, 14,958-triangle mother. The compiler report records zero planted-paw drift and neutral first/last frames for both.

Rebuild from the repository root:

```bash
python3 art/forest01/candidates/expression-listen-v1/build_listen_bidirectional.py \
  art/forest01/candidates/expression-listen-v1/listen-direction-v7-recipe.json \
  art/forest01/candidates/expression-listen-v1/listen-bidirectional-v1-recipe.json
script/build-pet-motions.sh \
  art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend \
  art/forest01/motion-profile-v1.json \
  art/forest01/candidates/expression-listen-v1/listen-bidirectional-v1-recipe.json \
  art/forest01/candidates/expression-listen-v1/listen-bidirectional-v1.blend \
  art/forest01/candidates/expression-listen-v1/review-bidirectional-v1
```

I inspected fixed front, side and three-quarter neutral, recoil, hold and recovery frames, plus all 79 front frames in each direction: [left video](listen-bidirectional-v1-left.mp4) and [contact sheet](listen-bidirectional-v1-left-contact.jpg); [right video](listen-bidirectional-v1-right.mp4) and [contact sheet](listen-bidirectional-v1-right-contact.jpg). The head direction and opposite ear beats are distinct and return to neutral without an obvious new hole. At full-body size, the recoil remains weak; the [right side hold](review-bidirectional-v1/side/ListenDirectionRightV1/frame-055.png) overlaps an ear with the branch antler, and the phrase can read as looking around. A bounded stronger-ear/3°-roll probe did not make that meaning clearer and narrowed the ear silhouette, so it was discarded. **Visual hold:** keep this as an editable bilateral baseline. No app resource, D06 status or production interaction changes. Both directions still need iPhone playback, facial gaze control and semantic approval before promotion.
