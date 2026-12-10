"""Mirror the reviewed listening gesture at the bone-channel level."""

import copy
import json
import sys
from pathlib import Path


def mirror_channel(channel, old_side, new_side):
    mirrored = []
    for bone, axis, scale in channel:
        prefix = f"ear_{old_side}_"
        if not bone.startswith(prefix) or axis != "x":
            raise ValueError(f"Cannot mirror non-ear X channel: {bone}/{axis}")
        mirrored.append([f"ear_{new_side}_{bone[len(prefix):]}", axis, -scale])
    return mirrored


def build(source):
    catalog = copy.deepcopy(source)
    original = catalog["clips"]
    if len(original) != 1 or original[0]["name"] != "ListenDirectionV7":
        raise ValueError("Expected the reviewed single-direction ListenDirectionV7 recipe")

    left = copy.deepcopy(original[0])
    left["name"] = "ListenDirectionLeftV1"
    right = copy.deepcopy(original[0])
    right["name"] = "ListenDirectionRightV1"
    catalog["channels"]["ear_r_flick_mirror"] = mirror_channel(
        catalog["channels"]["ear_l_flick"], "l", "r"
    )
    catalog["channels"]["ear_l_flick_mirror"] = mirror_channel(
        catalog["channels"]["ear_r_flick"], "r", "l"
    )
    right["fields"] = [
        {"ear_l_flick": "ear_r_flick_mirror",
         "ear_r_flick": "ear_l_flick_mirror"}.get(field, field)
        for field in right["fields"]
    ]
    mirrored = {"neck_yaw", "head_yaw", "head_roll", "tail_sway", "ear_target"}
    right["keys"] = [
        [row[0], *(-value if field in mirrored else value
                   for field, value in zip(left["fields"], row[1:]))]
        for row in left["keys"]
    ]
    catalog["clips"] = [left, right]
    return catalog


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: build_listen_bidirectional.py V7_RECIPE OUTPUT_JSON")
    source, target = map(Path, sys.argv[1:])
    catalog = build(json.loads(source.read_text()))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(catalog, indent=2) + "\n")
    print("LISTEN_BIDIRECTIONAL " + json.dumps({
        "clips": [clip["name"] for clip in catalog["clips"]],
        "output": str(target), "status": "visual_review_required",
    }))


if __name__ == "__main__":
    main()
