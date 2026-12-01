"""Measure stance-foot sliding and solve the world travel rate for an in-place gait.

blender -b --python script/audit-gait-contact.py -- gait.blend profile.json report.json
The measured speed is for visual movement only; it is never a user's pace.
"""

import json
import math
import sys
from pathlib import Path

import bpy


source, profile_path, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
profile = json.loads(profile_path.read_text())
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]
limbs = [limb["name"] for limb in profile["limbs"]]
frames = profile["frames"]
fps = profile["fps"]
assert len(limbs) == 4 and frames >= 25 and fps > 0

positions = {name: [] for name in limbs}
for frame in range(1, frames + 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    for name in limbs:
        positions[name].append((arm.matrix_world @ arm.pose.bones[f"{name}_lower"].tail).copy())

contact_height = 0.005
intervals = []
for index in range(frames - 1):
    for name in limbs:
        first, last = positions[name][index:index + 2]
        floor = min(point.z for point in positions[name])
        if first.z <= floor + contact_height and last.z <= floor + contact_height:
            intervals.append((name, (last.x - first.x) * fps))
assert intervals, "No stance intervals were found"

# Minimize the sum of squared horizontal stance speeds after root translation.
travel_speed = -sum(dx for _, dx in intervals) / len(intervals)


def report_at(speed):
    by_limb = {name: [] for name in limbs}
    for name, dx in intervals:
        by_limb[name].append(dx + speed)
    values = [value for speeds in by_limb.values() for value in speeds]
    return {
        "rms_stance_speed_mps": round(math.sqrt(sum(v * v for v in values) / len(values)), 6),
        "max_stance_speed_mps": round(max(abs(v) for v in values), 6),
        "stance_travel_m": {name: round(sum(abs(v) for v in speeds) / fps, 6)
                            for name, speeds in by_limb.items()},
        "stance_intervals": {name: len(speeds) for name, speeds in by_limb.items()},
    }


report = {
    "source": str(source), "profile": str(profile_path),
    "action": profile["action"], "fps": fps, "frames": frames,
    "contact_height_m": contact_height,
    "solved_root_speed_mps": round(travel_speed, 6),
    "root_advance_per_cycle_m": round(travel_speed * (frames - 1) / fps, 6),
    "stationary": report_at(0),
    "with_travel": report_at(travel_speed),
    "status": "contact_audit_visual_review_required",
}
assert report["with_travel"]["rms_stance_speed_mps"] < report["stationary"]["rms_stance_speed_mps"]
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2) + "\n")
print("GAIT_CONTACT " + json.dumps(report))
