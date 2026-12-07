"""Try a visible forearm/shin fold at the gathered bound apex.

blender -b --python-exit-code 1 --python build_run_fold_pose_probe.py -- \
    RUN_SOURCE.blend OUTPUT.blend
"""

import json
import math
import sys
from pathlib import Path

import bpy


arguments = sys.argv[sys.argv.index("--") + 1:]
source, output = map(Path, arguments[:2])
front_outward = "--front-outward" in arguments[2:]
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects["WB_FS_TRELLIS_deformation_probe"]
start, end = scene.frame_start, scene.frame_end


def pulse(t, left, right):
    return math.sin(math.pi * (t - left) / (right - left)) if left < t < right else 0


for frame in range(start, end + 1):
    scene.frame_set(frame)
    gather = pulse((frame - start) / (end - start), 0.22, 0.43)
    for name in ("front_l", "front_r", "hind_l", "hind_r"):
        target = bpy.data.objects[f"WB_gait_ankle_{name}"]
        if name.startswith("front"):
            target.location.x += 0.12 * gather
            if front_outward:
                target.location.y += (0.07 if name.endswith("l") else -0.07) * gather
            target.location.z += 0.09 * gather
        else:
            target.location.x -= 0.12 * gather
            target.location.z += 0.08 * gather
        target.keyframe_insert(data_path="location", frame=frame)

report = {"source": str(source), "frames": [start, end], "poses": [],
          "front_outward_m": 0.07 if front_outward else 0,
          "status": "visual_review_required"}
for frame in (1, 9, 21, 25):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    item = {"frame": frame, "legs": {}}
    for name in ("front_l", "front_r", "hind_l", "hind_r"):
        upper = arm.pose.bones[f"{name}_upper"]
        lower = arm.pose.bones[f"{name}_lower"]
        target = bpy.data.objects[f"WB_gait_ankle_{name}"]
        shoulder, elbow, ankle = (arm.matrix_world @ upper.head,
                                  arm.matrix_world @ lower.head,
                                  arm.matrix_world @ lower.tail)
        item["legs"][name] = {
            "shoulder_xyz": [round(v, 5) for v in shoulder],
            "elbow_xyz": [round(v, 5) for v in elbow],
            "ankle_xyz": [round(v, 5) for v in ankle],
            "ankle_error_m": round((ankle - target.location).length, 6),
        }
    report["poses"].append(item)
assert max(leg["ankle_error_m"] for pose in report["poses"]
           for leg in pose["legs"].values()) < 0.002
assert report["poses"][0]["legs"] == report["poses"][-1]["legs"]
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
lowest = float("inf")
max_ankle_error = 0.0
for frame in range(start, end + 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    lowest = min(lowest, min((evaluated.matrix_world @ vertex.co).z
                             for vertex in mesh.vertices))
    evaluated.to_mesh_clear()
    for name in ("front_l", "front_r", "hind_l", "hind_r"):
        ankle = arm.matrix_world @ arm.pose.bones[f"{name}_lower"].tail
        target = bpy.data.objects[f"WB_gait_ankle_{name}"].location
        max_ankle_error = max(max_ankle_error, (ankle - target).length)
report["lowest_mesh_z_m"] = round(lowest, 6)
report["max_ankle_error_m"] = round(max_ankle_error, 6)
assert lowest >= -0.505 and max_ankle_error < 0.002
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("RUN_FOLD " + json.dumps(report))
