"""Try explicit sagittal elbow/knee aims on the rejected gathered run.

blender -b --python build_run_joint_pose_probe.py -- SOURCE.blend OUTPUT.blend
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


source, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects["WB_FS_TRELLIS_deformation_probe"]
start, end = scene.frame_start, scene.frame_end


def pulse(t, left, right):
    return math.sin(math.pi * (t - left) / (right - left)) if left < t < right else 0


poles = {}
for name in ("front_l", "front_r", "hind_l", "hind_r"):
    pole = bpy.data.objects.new(f"WB_joint_aim_{name}", None)
    scene.collection.objects.link(pole)
    pole.empty_display_size = 0.015
    lower = arm.pose.bones[f"{name}_lower"]
    constraint = next(item for item in lower.constraints if item.type == "IK")
    constraint.pole_target = pole
    constraint.pole_angle = math.pi if name.startswith("front") else 0
    poles[name] = pole

for frame in range(start, end + 1):
    scene.frame_set(frame)
    t = (frame - start) / (end - start)
    gather = pulse(t, 0.22, 0.43)
    for name, pole in poles.items():
        upper = arm.pose.bones[f"{name}_upper"]
        shoulder = arm.matrix_world @ upper.head
        # The pole stays in each leg's sagittal plane. It follows the torso
        # instead of remaining at a world point while the body compresses.
        pole.location = shoulder + Vector((
            0.25 if name.startswith("front") else 0.35,
            0,
            -0.04,
        ))
        pole.keyframe_insert(data_path="location", frame=frame)
        target = bpy.data.objects[f"WB_gait_ankle_{name}"]
        target.location.z += 0.08 * gather
        target.keyframe_insert(data_path="location", frame=frame)

report = {"source": str(source), "frames": [start, end], "apex": [],
          "status": "visual_rejected_joint_aim_probe"}
for frame in (1, 9, 21, 25):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    item = {"frame": frame, "joints": {}, "ankle_errors_m": {}}
    for name in poles:
        upper = arm.pose.bones[f"{name}_upper"]
        lower = arm.pose.bones[f"{name}_lower"]
        joint = arm.matrix_world @ lower.head
        ankle = arm.matrix_world @ lower.tail
        target = bpy.data.objects[f"WB_gait_ankle_{name}"]
        item["joints"][name] = [round(value, 4) for value in joint]
        item["ankle_errors_m"][name] = round((ankle - target.location).length, 5)
    report["apex"].append(item)
assert max(error for item in report["apex"]
           for error in item["ankle_errors_m"].values()) < 0.002
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("JOINT_POSE " + json.dumps(report))
