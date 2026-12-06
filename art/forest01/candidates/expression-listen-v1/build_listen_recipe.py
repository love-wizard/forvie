"""Add directed ears to the Forest Spirit's planted listening pose.

The result is a single semantic motion recipe for review, independent of
eye and mouth work. It is not a shipped expression until the phone view passes.
"""

import copy
import json
import sys
from pathlib import Path


source, target = map(Path, sys.argv[1:3])
forward_ears = "--forward-ears" in sys.argv[3:]
targeted_ears = "--targeted-ears" in sys.argv[3:]
if forward_ears and targeted_ears:
    raise ValueError("Choose only one ear direction study")
catalog = json.loads(source.read_text())
original = next(clip for clip in catalog["clips"] if clip["name"] == "Listen")
clip = copy.deepcopy(original)
clip["name"] = ("ListenExpressiveV3" if targeted_ears else
                "ListenExpressiveV2" if forward_ears else "ListenExpressiveV1")
clip["fields"].extend(("ear_fold", "ear_l_flick"))
ear_values = ({1: (0, 0), 9: (0, 0), 19: (1, 0),
               37: (1, 0), 51: (0, 0), 61: (0, 0)}
              if targeted_ears else
              {1: (0, 0), 9: (1, 0), 19: (3, 1),
               37: (3, 1), 51: (1, 0), 61: (0, 0)}
              if forward_ears else
              {1: (0, 0), 9: (2, 0), 19: (7, 3),
               37: (7, 3), 51: (3, 1), 61: (0, 0)})
if forward_ears or targeted_ears:
    catalog["channels"]["ear_forward"] = [
        ["ear_l_base", "y", 1], ["ear_r_base", "y", 1],
        ["ear_l_tip", "y", 0.25], ["ear_r_tip", "y", 0.25],
    ]
    clip["fields"].append("ear_forward")
if targeted_ears:
    catalog["channels"]["ear_target"] = [
        ["ear_l_base", "z", 1], ["ear_r_base", "z", 1],
        ["ear_l_tip", "z", 0.2], ["ear_r_tip", "z", 0.2],
    ]
    clip["fields"].append("ear_target")
for key in clip["keys"]:
    frame = key[0]
    key[clip["fields"].index("head_roll") + 1] = {
        1: 0, 9: 0, 19: 1, 37: 1, 51: 0, 61: 0,
    }[frame] if targeted_ears else {
        1: 0, 9: 2, 19: 7, 37: 7, 51: 3, 61: 0,
    }[frame]
    if targeted_ears:
        key[clip["fields"].index("head_yaw") + 1] = {
            1: 0, 9: 1, 19: 3, 37: 3, 51: 1, 61: 0,
        }[frame]
    key.extend(ear_values[frame])
    if forward_ears or targeted_ears:
        key.append({1: 0, 9: 4, 19: 10, 37: 10, 51: 4, 61: 0}[frame]
                   if forward_ears else
                   {1: 0, 9: 3, 19: 8, 37: 8, 51: 3, 61: 0}[frame])
    if targeted_ears:
        key.append({1: 0, 9: 12, 19: 30, 37: 30, 51: 12, 61: 0}[frame])
catalog["clips"] = [clip]
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(catalog, indent=2) + "\n")
print("LISTEN_RECIPE " + json.dumps({
    "clip": clip["name"], "frames": [clip["keys"][0][0], clip["keys"][-1][0]],
    "fields": clip["fields"], "source": str(source), "status": "visual_candidate_only",
}))
