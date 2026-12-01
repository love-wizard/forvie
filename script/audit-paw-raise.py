"""Measure one raised paw and three planted paw bones through an action.

blender -b --python script/audit-paw-raise.py -- action.blend profile.json front_r_paw report.json
"""

import json
import sys
from pathlib import Path

import bpy


source, profile_path, raised_alias, output = sys.argv[sys.argv.index("--") + 1:]
profile = json.loads(Path(profile_path).read_text())
raised = profile["bone_map"][raised_alias]
paws = [profile["bone_map"][alias] for alias in profile["paw_bones"]]
assert raised in paws
bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]


def positions():
    return {
        name: arm.matrix_world @ arm.pose.bones[name].tail
        for name in paws
    }


scene.frame_set(scene.frame_start)
origin = positions()
peak_height = 0.0
peak_frame = scene.frame_start
max_support_drift = {name: 0.0 for name in paws if name != raised}
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    current = positions()
    height = current[raised].z - origin[raised].z
    if height > peak_height:
        peak_height, peak_frame = height, frame
    for name in max_support_drift:
        max_support_drift[name] = max(
            max_support_drift[name], (current[name] - origin[name]).length
        )
scene.frame_set(scene.frame_end)
end = positions()
report = {
    "source": source,
    "raised_paw": raised,
    "peak_height_m": round(peak_height, 6),
    "peak_frame": peak_frame,
    "support_paw_drift_m": {
        name: round(value, 6) for name, value in max_support_drift.items()
    },
    "return_error_m": round(max(
        (end[name] - origin[name]).length for name in paws
    ), 6),
}
Path(output).write_text(json.dumps(report, indent=2) + "\n")
print("PAW_RAISE_AUDIT " + json.dumps(report))
