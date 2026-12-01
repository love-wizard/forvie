"""Retarget actions across rest-bone edits while preserving skin deformation.

Usage: blender --python-exit-code 1 -b --python retarget-pet-actions-by-deform.py -- \
       OLD_ACTION_LIBRARY.blend NEW_RIG.blend OUTPUT.blend LiftIn,LiftOut

The two armatures must have identical joint names, hierarchy and mesh topology.
Each target pose reproduces source_pose @ inverse(source_rest) @ target_rest.
The output report measures every skinned vertex in every retargeted frame.
"""

import json
import math
import sys
from pathlib import Path

import bpy


source_path, target_path, output_path = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
clip_names = sys.argv[sys.argv.index("--") + 4].split(",")
assert clip_names and len(set(clip_names)) == len(clip_names)
arm_name = "WB_FS_TRELLIS_deformation_probe"
mesh_name = "WB_FS_v1.0_continuous_mobile_probe"


def evaluated_vertices(body):
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    vertices = [tuple(evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    return vertices


bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
source_scene = bpy.context.scene
source_arm = bpy.data.objects[arm_name]
source_body = bpy.data.objects[mesh_name]
source_bones = {bone.name: bone for bone in source_arm.data.bones}
source_parents = {bone.name: bone.parent.name if bone.parent else None
                  for bone in source_arm.data.bones}
source_data = {}
for clip_name in clip_names:
    action_name = f"WB_FS_v1.0_{clip_name}"
    action = bpy.data.actions[action_name]
    source_arm.animation_data.action = action
    start, end = map(int, action.frame_range)
    frame_data = {}
    for frame in range(start, end + 1):
        source_scene.frame_set(frame)
        bpy.context.view_layer.update()
        deforms = {
            name: source_arm.pose.bones[name].matrix.copy()
            @ source_bones[name].matrix_local.inverted()
            for name in source_bones
        }
        frame_data[frame] = {"deforms": deforms,
                             "vertices": evaluated_vertices(source_body)}
    source_data[clip_name] = frame_data

bpy.ops.wm.open_mainfile(filepath=str(target_path.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[arm_name]
body = bpy.data.objects[mesh_name]
assert set(arm.data.bones.keys()) == set(source_bones)
assert len(body.data.vertices) == len(next(iter(next(iter(source_data.values())).values()))["vertices"])
assert all((bone.parent.name if bone.parent else None) == source_parents[bone.name]
           for bone in arm.data.bones)
ordered_bones = sorted(arm.data.bones, key=lambda bone: len(bone.parent_recursive))
arm.animation_data_create()
report = {"source": str(source_path), "target_rig": str(target_path),
          "bones": len(arm.data.bones), "vertices": len(body.data.vertices),
          "clips": {}, "status": "retarget_visual_candidate_only"}

for clip_name, frame_data in source_data.items():
    action_name = f"WB_FS_v1.0_{clip_name}"
    assert action_name not in bpy.data.actions
    action = bpy.data.actions.new(action_name)
    action.use_fake_user = True
    arm.animation_data.action = action
    max_vertex_delta = 0.0
    worst_frame = None
    for frame, captured in frame_data.items():
        scene.frame_set(frame)
        for bone in ordered_bones:
            pose = arm.pose.bones[bone.name]
            pose.rotation_mode = "QUATERNION"
            pose.matrix = captured["deforms"][bone.name] @ bone.matrix_local
            bpy.context.view_layer.update()
        for bone in ordered_bones:
            pose = arm.pose.bones[bone.name]
            for path in ("location", "rotation_quaternion", "scale"):
                pose.keyframe_insert(data_path=path, frame=frame)
        for before, after in zip(captured["vertices"], evaluated_vertices(body)):
            delta = math.dist(before, after)
            if delta > max_vertex_delta:
                max_vertex_delta, worst_frame = delta, frame
    report["clips"][clip_name] = {
        "frame_range": list(action.frame_range),
        "max_evaluated_vertex_delta_m": max_vertex_delta,
        "worst_frame": worst_frame,
    }
    if max_vertex_delta > 1e-5:
        raise RuntimeError(
            f"{clip_name} changes the visible mesh by {max_vertex_delta:.6f} m "
            f"at frame {worst_frame}; refusing to save a retargeted asset"
        )

arm.animation_data.action = bpy.data.actions[f"WB_FS_v1.0_{clip_names[0]}"]
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output_path.resolve()))
output_path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("RETARGET " + json.dumps(report))
