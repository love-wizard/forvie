"""Audit contact slip while a walk start/stop ramps to the loop's travel speed.

blender -b --python script/audit-gait-transition-contact.py -- transition.blend gait-contact.json start|stop report.json
"""

import json
import math
import sys
from pathlib import Path

import bpy


source = Path(sys.argv[sys.argv.index("--") + 1])
contact_path = Path(sys.argv[sys.argv.index("--") + 2])
kind = sys.argv[sys.argv.index("--") + 3]
output = Path(sys.argv[sys.argv.index("--") + 4])
assert kind in {"start", "stop"}
contact = json.loads(contact_path.read_text())
profile = json.loads(Path(contact["profile"]).read_text())
speed = contact["solved_root_speed_mps"]
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]
names = [limb["name"] for limb in profile["limbs"]]
frames = scene.frame_end - scene.frame_start + 1
assert frames >= 12 and len(names) == 4
fps = profile["fps"]
positions = {name: [] for name in names}
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    for name in names:
        positions[name].append((arm.matrix_world @ arm.pose.bones[f"{name}_lower"].tail).copy())


def smoothstep(value):
    return value * value * (3 - 2 * value)


def ramp_speed(index):
    progress = smoothstep((index + 0.5) / (frames - 1))
    return speed * (progress if kind == "start" else 1 - progress)


floor = {name: min(point.z for point in points) for name, points in positions.items()}
intervals = []
for index in range(frames - 1):
    for name in names:
        first, last = positions[name][index:index + 2]
        if first.z <= floor[name] + 0.005 and last.z <= floor[name] + 0.005:
            intervals.append((name, index, (last.x - first.x) * fps))
assert intervals


def measure(moving):
    by_paw = {name: [] for name in names}
    for name, index, local_speed in intervals:
        by_paw[name].append(local_speed + (ramp_speed(index) if moving else 0))
    all_speeds = [value for paw in by_paw.values() for value in paw]
    return {
        "rms_stance_speed_mps": round(math.sqrt(sum(v * v for v in all_speeds)
                                               / len(all_speeds)), 6),
        "max_stance_speed_mps": round(max(abs(v) for v in all_speeds), 6),
        "stance_travel_m": {name: round(sum(abs(v) for v in values) / fps, 6)
                            for name, values in by_paw.items()},
        "stance_intervals": {name: len(values) for name, values in by_paw.items()},
    }


report = {
    "source": str(source), "loop_contact": str(contact_path),
    "kind": kind, "frames": frames, "fps": fps,
    "ramp_root_advance_m": round(sum(ramp_speed(i) for i in range(frames - 1)) / fps, 6),
    "stationary": measure(False), "with_ramp": measure(True),
    "status": "transition_contact_visual_review_required",
}
output.write_text(json.dumps(report, indent=2) + "\n")
print("GAIT_TRANSITION_CONTACT " + json.dumps(report))
