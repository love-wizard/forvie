"""Test a signed hind-knee bend on the baked v11 jump without changing the mother.

Usage: blender -b --python-exit-code 1 --python probe_jump_signed_hind_bend.py -- INPUT.blend OUTPUT.blend REVIEW_DIR
This is a bounded diagnostic, not an accepted jump compiler.
"""

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


arguments = sys.argv[sys.argv.index("--") + 1:]
source, target, review_dir = map(Path, arguments[:3])
skip_render = "--skip-render" in arguments[3:]
review_dir.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects["WB_FS_TRELLIS_deformation_probe"]
assert not any(arm.pose.bones[f"hind_{side}_lower"].constraints for side in "rl")

original = arm.animation_data.action
assert original is not None
action = original.copy()
action.name = "JumpInPlaceSignedHindBendProbe"
arm.animation_data.action = action

# The isolated mother pose folds toward negative world-Y rotation. The baked
# v11 airborne lower leg rotates in the opposite direction. Hold a coherent
# signed flex through flight, and return before foot contact.
bends = {1: 0, 5: -10, 8: -25, 11: -40, 16: -55, 20: -45, 24: -15, 27: 0, 30: 0, 36: 0}
for frame, degrees in bends.items():
    scene.frame_set(frame)
    for side in "rl":
        bone = arm.pose.bones[f"hind_{side}_lower"]
        rest = bone.bone.matrix_local.to_quaternion()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = rest.inverted() @ Quaternion((0, 1, 0), math.radians(degrees)) @ rest
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=bone.name)


def hind_toes(frame):
    scene.frame_set(frame)
    evaluated = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return {side: evaluated.matrix_world @ evaluated.pose.bones[f"hind_{side}_paw"].tail
            for side in "rl"}


candidate_apex = hind_toes(16)
candidate_seam = {frame: hind_toes(frame) for frame in (1, 36)}
arm.animation_data.action = original
baseline_apex = hind_toes(16)
baseline_seam = {frame: hind_toes(frame) for frame in (1, 36)}
arm.animation_data.action = action
assert all((candidate_seam[frame][side] - baseline_seam[frame][side]).length < 1e-5
           for frame in (1, 36) for side in "rl")

report = {
    "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    "action": action.name,
    "bend_degrees": bends,
    "apex_hind_toe_delta_m": {
        side: round((candidate_apex[side] - baseline_apex[side]).length, 6)
        for side in "rl"
    },
    "seam_max_delta_m": max((candidate_seam[frame][side] - baseline_seam[frame][side]).length
                            for frame in (1, 36) for side in "rl"),
    "status": "offline_visual_probe",
}
assert min(report["apex_hind_toe_delta_m"].values()) > 0.05

scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.render.resolution_x = scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
camera = scene.camera
assert camera is not None
camera_data = camera.data
camera_data.type = "ORTHO"
camera_data.ortho_scale = 1.8
center = Vector((0.24, 0, 0))
if not skip_render:
    for frame in (1, 5, 11, 16, 20, 27, 36):
        scene.frame_set(frame)
        for name, offset in (("side", Vector((0.15, -2.2, 0.55))),
                             ("quarter", Vector((1.1, -1.2, 0.65)))):
            camera.location = center + offset
            camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str((review_dir / f"{name}-{frame:03}.png").resolve())
            bpy.ops.render.render(write_still=True)

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("SIGNED_HIND_BEND " + json.dumps(report))
