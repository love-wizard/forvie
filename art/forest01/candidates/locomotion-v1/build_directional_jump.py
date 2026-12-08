"""Author and audit a forward quadruped jump candidate on the four-leg flex rig.

Usage: blender --python-exit-code 1 -b --python build_directional_jump.py -- SOURCE TARGET REVIEW_DIR [v9-leap|v10-inplace|v11-inplace]
The authored timeline is deliberately separate from the old vertical-lift probe.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jump_recipe import in_place_jump_keys, low_arc_jump_keys


arguments = sys.argv[sys.argv.index("--") + 1:]
source, target, review_dir = map(Path, arguments[:3])
variant = arguments[3] if len(arguments) > 3 else "v8"
assert variant in {"v8", "v9-leap", "v10-inplace", "v11-inplace"}, variant
travel_distance = 0.0 if variant in {"v10-inplace", "v11-inplace"} else 0.48
review_dir.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
scene.frame_start, scene.frame_end, scene.render.fps = 1, 36, 30
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.render.resolution_x = scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
arm = bpy.data.objects["WB_FS_TRELLIS_deformation_probe"]
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
assert len(arm.data.bones) == 31
root = arm.pose.bones["root"]

# frame, root X, root Z, fore wrist X offset, fore wrist Z,
# hind wrist X offset, hind wrist Z, body/head/tail pitch degrees.
# Forefeet release first; hindfeet push from planted targets. The forefeet
# contact before the hindfeet. All wrist coordinates are in world space.
keys = (
    (1,  0.00,  0.000, 0.00, -0.390, 0.00, -0.390,   0,  0,  0),
    (5,  0.00, -0.025, 0.00, -0.390, 0.00, -0.390,   4,  3, -4),
    (8,  0.04,  0.040, 0.08, -0.290, 0.00, -0.390, -12, -5, -9),
    (11, 0.12,  0.150, 0.15, -0.230, 0.04, -0.250, -10, -4, -6),
    # Phone v6 folded limbs into the chest/hip; Blender v7 extended them too
    # far and read as hovering. Keep visible tuck with more skin clearance.
    (16, 0.25,  0.250, 0.22, -0.055, 0.28, -0.065, -10,  0,  8),
    (20, 0.34,  0.210, 0.425, -0.080, 0.39, -0.080,   3,  2, 10),
    (24, 0.42, -0.010, 0.48, -0.390, 0.46, -0.250,   8,  4,  2),
    (27, 0.48, -0.012, 0.48, -0.390, 0.48, -0.390,   4,  5, -3),
    (30, 0.48, -0.009, 0.48, -0.390, 0.48, -0.390,   2,  2, -2),
    (36, 0.48,  0.000, 0.48, -0.390, 0.48, -0.390,   0,  0,  0),
)
if variant in {"v9-leap", "v10-inplace", "v11-inplace"}:
    # A directional bound: compress, rise from planted hind feet, stretch the
    # airborne silhouette, then reach with the forefeet before hind landing.
    keys = (
        (1,  0.00,  0.000, 0.00, -0.390, 0.00, -0.390,   0,  0,  0),
        (5,  0.00, -0.040, 0.00, -0.390, 0.00, -0.390,   6,  4, -5),
        (8,  0.04,  0.060, 0.10, -0.270, 0.00, -0.390, -21, -5, -8),
        (11, 0.12,  0.170, 0.20, -0.120, 0.02, -0.190, -25, -3, -6),
        (16, 0.25,  0.270, 0.32,  0.020, 0.13, -0.100, -23,  0,  6),
        (20, 0.34,  0.215, 0.42, -0.055, 0.31, -0.070,   4,  2,  8),
        (24, 0.42, -0.010, 0.48, -0.390, 0.46, -0.250,   9,  4,  2),
        (27, 0.48, -0.012, 0.48, -0.390, 0.48, -0.390,   4,  5, -3),
        (30, 0.48, -0.009, 0.48, -0.390, 0.48, -0.390,   2,  2, -2),
        (36, 0.48,  0.000, 0.48, -0.390, 0.48, -0.390,   0,  0,  0),
    )
if variant in {"v10-inplace", "v11-inplace"}:
    keys = in_place_jump_keys(keys)
if variant == "v11-inplace":
    keys = low_arc_jump_keys(keys)

targets = {}
for limb in ("front_l", "front_r", "hind_l", "hind_r"):
    rest_wrist = arm.matrix_world @ arm.data.bones[f"{limb}_lower"].tail_local
    target_obj = bpy.data.objects.new(f"{limb} directional jump wrist", None)
    scene.collection.objects.link(target_obj)
    target_obj.location = rest_wrist
    constraint = arm.pose.bones[f"{limb}_lower"].constraints.new("IK")
    constraint.target = target_obj
    constraint.chain_count = 2
    targets[limb] = (target_obj, rest_wrist)


def pitch_bone(name, degrees, frame):
    bone = arm.pose.bones[name]
    bone.rotation_mode = "QUATERNION"
    axis = arm.data.bones[name].matrix_local.to_quaternion().inverted() @ Vector((0, 1, 0))
    bone.rotation_quaternion = Quaternion(axis, math.radians(degrees))
    bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)


for frame, travel, rise, fdx, fz, hdx, hz, pitch, head, tail in keys:
    # Root local X maps to world X; local Y maps to world Z.
    root.location.x, root.location.y = travel, rise
    root.keyframe_insert(data_path="location", frame=frame)
    pitch_bone("root", pitch, frame)
    pitch_bone("head", head, frame)
    pitch_bone("tail_1", tail, frame)
    for limb, (target_obj, rest_wrist) in targets.items():
        dx, z = (fdx, fz) if limb.startswith("front") else (hdx, hz)
        target_obj.location = Vector((rest_wrist.x + dx, rest_wrist.y, z))
        target_obj.keyframe_insert(data_path="location", frame=frame)

# Correct the paw toe on *every* grounded frame, including horizontal slip.
# Landing toes are exactly the rest-position toes at the chosen travel distance.
rest_toes = {
    limb: arm.matrix_world @ arm.data.bones[f"{limb}_paw"].tail_local
    for limb in targets
}
contact_frames = {}
for frame in range(1, 6):
    contact_frames[frame] = {limb: 0.0 for limb in targets}
for frame in range(6, 9):
    contact_frames[frame] = {limb: 0.0 for limb in targets if limb.startswith("hind")}
for frame in range(24, 27):
    contact_frames[frame] = {limb: travel_distance for limb in targets if limb.startswith("front")}
for frame in range(27, 37):
    contact_frames[frame] = {limb: travel_distance for limb in targets}

for frame, grounded in contact_frames.items():
    scene.frame_set(frame)
    for _ in range(8):
        evaluated = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for limb, travel in grounded.items():
            target_obj = targets[limb][0]
            toe = evaluated.matrix_world @ evaluated.pose.bones[f"{limb}_paw"].tail
            target_obj.location.x += rest_toes[limb].x + travel - toe.x
            target_obj.location.z += -0.48 - toe.z
        bpy.context.view_layer.update()
    for limb in grounded:
        targets[limb][0].keyframe_insert(data_path="location", frame=frame)

# Fixed camera and floor make forward travel and contact visible in every frame.
world = bpy.data.worlds.new("Directional jump review world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
scene.world = world
floor_mesh = bpy.data.meshes.new("review floor mesh")
floor_mesh.from_pydata([(-2, -2, -0.485), (2, -2, -0.485),
                        (2, 2, -0.485), (-2, 2, -0.485)], [], [(0, 1, 2, 3)])
floor = bpy.data.objects.new("review floor", floor_mesh)
scene.collection.objects.link(floor)
material = bpy.data.materials.new("review matte floor")
material.diffuse_color = (0.55, 0.54, 0.51, 1)
floor.data.materials.append(material)
light_data = bpy.data.lights.new("jump softbox", "AREA")
light = bpy.data.objects.new("jump softbox", light_data)
scene.collection.objects.link(light)
light.location = (0.4, -1.6, 1.8)
light_data.energy, light_data.size = 520, 1.6
camera_data = bpy.data.cameras.new("fixed jump side camera")
camera = bpy.data.objects.new("fixed jump side camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = 1.8
center = Vector((0.24, 0, 0))
camera.location = center + Vector((0.15, -2.2, 0.55))
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()

samples = {}
for frame in (1, 5, 8, 11, 16, 20, 24, 27, 30, 36):
    scene.frame_set(frame)
    evaluated = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    toes, wrist_errors = {}, {}
    reach = {}
    for limb, (target_obj, _) in targets.items():
        toe = evaluated.matrix_world @ evaluated.pose.bones[f"{limb}_paw"].tail
        wrist = evaluated.matrix_world @ evaluated.pose.bones[f"{limb}_lower"].tail
        toes[limb] = toe.z
        wrist_errors[limb] = (wrist - target_obj.location).length
        shoulder = evaluated.matrix_world @ evaluated.pose.bones[f"{limb}_upper"].head
        upper = arm.data.bones[f"{limb}_upper"].length
        lower = arm.data.bones[f"{limb}_lower"].length
        reach[limb] = {
            "shoulder_to_target_m": (target_obj.location - shoulder).length,
            "two_bone_length_m": upper + lower,
        }
    samples[str(frame)] = {
        "root_x_m": root.location.x,
        "root_z_m": root.location.y,
        "toes_z_m": toes,
        "wrist_error_m": wrist_errors,
        "reach": reach,
    }
    scene.render.filepath = str((review_dir / f"frame-{frame:03d}.png").resolve())
    bpy.ops.render.render(write_still=True)

# Inspect evaluated poses between the authored keys, not just the stills.
trajectory = {}
max_wrist_error_m = 0.0
worst_wrist_error = None
max_floor_penetration_m = 0.0
for frame in range(1, 37):
    scene.frame_set(frame)
    evaluated = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    trajectory[frame] = {}
    for limb, (target_obj, _) in targets.items():
        toe = evaluated.matrix_world @ evaluated.pose.bones[f"{limb}_paw"].tail
        wrist = evaluated.matrix_world @ evaluated.pose.bones[f"{limb}_lower"].tail
        trajectory[frame][limb] = (toe.x, toe.z)
        error = (wrist - target_obj.location).length
        if error > max_wrist_error_m:
            max_wrist_error_m = error
            worst_wrist_error = {"frame": frame, "limb": limb, "error_m": error}
        max_floor_penetration_m = max(max_floor_penetration_m, -0.485 - toe.z)

contact_spans = {
    "all_before_launch": (1, 5, ("front_l", "front_r", "hind_l", "hind_r")),
    "hind_push": (5, 8, ("hind_l", "hind_r")),
    "front_landing": (24, 27, ("front_l", "front_r")),
    "all_recovery": (27, 36, ("front_l", "front_r", "hind_l", "hind_r")),
}
contact_toe_x_range_m = {}
for name, (start, end, limbs) in contact_spans.items():
    contact_toe_x_range_m[name] = {
        limb: max(trajectory[frame][limb][0] for frame in range(start, end + 1))
        - min(trajectory[frame][limb][0] for frame in range(start, end + 1))
        for limb in limbs
    }


def evaluated_vertices():
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    vertices = [tuple(evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    return vertices


pre_bake_vertices = {}
for frame in range(1, 37):
    scene.frame_set(frame)
    pre_bake_vertices[frame] = evaluated_vertices()

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
bpy.ops.nla.bake(frame_start=1, frame_end=36, step=1, only_selected=False,
                 visual_keying=True, clear_constraints=True,
                 use_current_action=False, bake_types={"POSE"})
arm.animation_data.action.name = (
    "WB_FS_v1.0_JumpInPlace_v11_candidate" if variant == "v11-inplace"
    else "WB_FS_v1.0_JumpInPlace_v10_candidate" if variant == "v10-inplace"
    else "WB_FS_v1.0_DirectionalJumpCandidate"
)
assert tuple(arm.animation_data.action.frame_range) == (1.0, 36.0), (
    "Jump bake inherited a source action outside the 36-frame clip",
    tuple(arm.animation_data.action.frame_range),
)
bpy.ops.object.mode_set(mode="OBJECT")
for target_obj, _ in targets.values():
    bpy.data.objects.remove(target_obj, do_unlink=True)
max_bake_mesh_delta_m = 0.0
for frame in range(1, 37):
    scene.frame_set(frame)
    for before, after in zip(pre_bake_vertices[frame], evaluated_vertices()):
        max_bake_mesh_delta_m = max(
            max_bake_mesh_delta_m,
            math.sqrt(sum((a - b) ** 2 for a, b in zip(before, after))),
        )
report = {
    "source": str(source), "frames": 36, "fps": 30,
    "pose_variant": "v8-balanced-airborne-limbs" if variant == "v8" else variant,
    "horizontal_travel_m": travel_distance, "bones": len(arm.data.bones),
    "triangles": sum(len(poly.vertices) - 2 for poly in body.data.polygons),
    "baked_action_frame_range": list(arm.animation_data.action.frame_range),
    "max_bake_mesh_delta_m": max_bake_mesh_delta_m,
    "max_wrist_error_m": max_wrist_error_m,
    "worst_wrist_error": worst_wrist_error,
    "max_floor_penetration_m": max_floor_penetration_m,
    "contact_toe_x_range_m": contact_toe_x_range_m,
    "samples": samples, "status": "visual_candidate_only",
}
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("DIRECTIONAL_JUMP " + json.dumps(report))
