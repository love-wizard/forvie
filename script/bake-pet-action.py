"""Bake a reviewed pet IK action and compare its evaluated mesh frame by frame.

blender -b --python script/bake-pet-action.py -- input.blend profile.json output.blend
"""

import json
import sys
from pathlib import Path

import bpy


source, profile_path, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
profile = json.loads(profile_path.read_text())
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]
mesh = bpy.data.objects[profile["mesh"]]
names = [limb["name"] for limb in profile["limbs"]]
first, last = scene.frame_start, scene.frame_end
assert last > first


def ankles():
    return {name: (arm.matrix_world @ arm.pose.bones[f"{name}_lower"].tail).copy()
            for name in names}


def mesh_positions():
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    points = [evaluated.matrix_world @ vertex.co for vertex in data.vertices]
    evaluated.to_mesh_clear()
    return points


before_ankles = {}
before_mesh = {}
for frame in range(first, last + 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    before_ankles[frame] = ankles()
    before_mesh[frame] = mesh_positions()

bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.select_all(action="SELECT")
result = bpy.ops.nla.bake(
    frame_start=first, frame_end=last, step=1, only_selected=True,
    visual_keying=True, clear_constraints=True, use_current_action=False,
    bake_types={"POSE"}, channel_types={"LOCATION", "ROTATION", "SCALE"},
)
assert result == {"FINISHED"}, result
bpy.ops.object.mode_set(mode="OBJECT")
baked = arm.animation_data.action
assert baked is not None
baked.name = profile["action"].removesuffix("_prototype") + "_baked"
baked.use_fake_user = True
for obj in list(scene.objects):
    if obj.name.startswith(("WB_gait_ankle_", "WB_gait_level_")):
        bpy.data.objects.remove(obj, do_unlink=True)

max_ankle_difference = 0.0
max_mesh_difference = 0.0
lowest_z = float("inf")
for frame in range(first, last + 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    after_ankles = ankles()
    max_ankle_difference = max(max_ankle_difference, *(
        (after_ankles[name] - before_ankles[frame][name]).length for name in names
    ))
    after_mesh = mesh_positions()
    max_mesh_difference = max(max_mesh_difference, *(
        (after - before).length for after, before
        in zip(after_mesh, before_mesh[frame])
    ))
    lowest_z = min(lowest_z, *(point.z for point in after_mesh))

report = {"source": str(source), "action": baked.name,
          "bones": len(arm.data.bones), "frames": [first, last],
          "max_ankle_bake_difference_m": round(max_ankle_difference, 6),
          "max_mesh_bake_difference_m": round(max_mesh_difference, 6),
          "lowest_mesh_z_m": round(lowest_z, 6),
          "remaining_constraints": sum(len(bone.constraints) for bone in arm.pose.bones),
          "status": "baked_visual_review_candidate"}
assert report["remaining_constraints"] == 0, report
assert max_ankle_difference < 0.002 and max_mesh_difference < 0.002, report
assert lowest_z >= profile["floor_z_m"] - 0.015, report
scene.frame_set(first)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("BAKED_PET_ACTION " + json.dumps(report))
