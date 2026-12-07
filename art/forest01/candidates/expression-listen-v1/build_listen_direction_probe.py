"""Build a planted, sound-directed Listening pose from the shared recipe."""

import copy
import json
import sys
from pathlib import Path


if len(sys.argv) != 3:
    raise SystemExit("usage: build_listen_direction_probe.py SOURCE_JSON OUTPUT_JSON")
source, target = map(Path, sys.argv[1:3])
catalog = json.loads(source.read_text())
base = next(clip for clip in catalog["clips"] if clip["name"] == "Listen")
clip = copy.deepcopy(base)
clip["name"] = "ListenDirectionV7"
clip["fields"] = [
    "neck_yaw", "neck_pitch", "head_yaw", "head_pitch", "head_roll",
    "tail_sway", "ear_forward", "ear_target", "ear_l_flick", "ear_r_flick",
]
catalog["channels"].update({
    "ear_forward": [
        ["ear_l_base", "y", 1], ["ear_r_base", "y", 1],
        ["ear_l_tip", "y", 0.25], ["ear_r_tip", "y", 0.25],
    ],
    "ear_target": [
        ["ear_l_base", "z", 1], ["ear_r_base", "z", 1],
        ["ear_l_tip", "z", 0.2], ["ear_r_tip", "z", 0.2],
    ],
    "ear_l_flick": [
        ["ear_l_base", "x", 1], ["ear_l_tip", "x", -0.6],
    ],
})
poses = {
    1:  (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    # Reuse the approved EarTouch recoil direction, then follow the sound.
    4:  (0, 0, 0, 0, 0, 0, 0, 0, 30, 12),
    7:  (0, 0, 0, 0, 0, 0, 2, -4, -22, -8),
    9:  (-1, 0, -2, -1, 0, 0, 6, -8, 5, 0),
    19: (-7, -1, -12, -3, 0, 0, 14, -20, 2, 0),
    55: (-7, -1, -12, -3, 0, 0, 14, -20, 0, 0),
    69: (-3, 0, -4, -1, 0, 0, 5, -8, 0, 0),
    79: (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
}
clip["keys"] = [[frame, *values] for frame, values in poses.items()]
clip["review_frames"] = [1, 4, 7, 19, 55, 79]
clip["min_visible_displacement_m"] = 0.04
catalog["clips"] = [clip]
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(catalog, indent=2) + "\n")
print("LISTEN_DIRECTION " + json.dumps({
    "name": clip["name"], "frames": list(poses), "source": str(source),
    "status": "visual_review_required",
}))
