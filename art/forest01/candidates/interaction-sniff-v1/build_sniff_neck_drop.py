"""Add a planted neck drop to an existing Forest Spirit Sniff action.

blender -b --python build_sniff_neck_drop.py -- SOURCE.blend TARGET.blend
The result is a visual candidate. A clean geometry report cannot approve it.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
arm = bpy.data.objects["WB_FS_TRELLIS_deformation_probe"]
mesh = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
action = bpy.data.actions["WB_FS_v1.0_Sniff"]
arm.animation_data.action = action
neck = arm.pose.bones["neck"]
rest_inverse = arm.data.bones["neck"].matrix_local.to_quaternion().inverted()
depths = {1: 0.0, 12: 0.0, 24: 0.055, 34: 0.055,
          43: 0.025, 55: 0.075, 67: 0.075, 82: 0.0}
for frame, depth in depths.items():
    bpy.context.scene.frame_set(frame)
    neck.location = rest_inverse @ Vector((0, 0, -depth))
    neck.keyframe_insert(data_path="location", frame=frame)

paws = [arm.pose.bones[name] for name in
        ("front_l_paw", "front_r_paw", "hind_l_paw", "hind_r_paw")]
samples = {}
initial_paws = None
for frame in range(1, 83):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    points = [arm.matrix_world @ bone.tail for bone in paws]
    if initial_paws is None:
        initial_paws = points
    drift = max((a - b).length for a, b in zip(points, initial_paws))
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated_mesh = evaluated.to_mesh()
    minimum_z = min((evaluated.matrix_world @ vertex.co).z
                    for vertex in evaluated_mesh.vertices)
    evaluated.to_mesh_clear()
    samples[str(frame)] = {"paw_drift_m": round(drift, 7),
                           "minimum_world_z_m": round(minimum_z, 6)}
max_drift = max(item["paw_drift_m"] for item in samples.values())
minimum_z = min(item["minimum_world_z_m"] for item in samples.values())
assert max_drift < 0.002, max_drift
assert minimum_z > -0.51, minimum_z
assert (neck.location - Vector((0, 0, 0))).length < 1e-6
target.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
report = {"source": str(source), "target": str(target),
          "action": action.name, "neck_drop_m_by_frame": depths,
          "max_paw_drift_m": max_drift, "minimum_world_z_m": minimum_z,
          "status": "visual_review_required", "samples": samples}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("SNIFF_NECK_DROP " + json.dumps({
    "max_paw_drift_m": max_drift, "minimum_world_z_m": minimum_z,
    "status": report["status"]}))
