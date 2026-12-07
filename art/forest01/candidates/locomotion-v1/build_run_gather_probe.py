"""Reproduce a visually rejected gathered/extended Forest Spirit run probe.

blender -b --python-exit-code 1 --python build_run_gather_probe.py -- \
  forest-spirit-v13-flex-four-rig.blend run-gait-profile-v16.json OUTPUT.blend

This deliberately tests torso compression, paw crossing and flight paw pitch.
It is diagnostic source, not a production gait or exporter.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


source, profile_path, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
profile = json.loads(profile_path.read_text())
assert profile["schema"] == 1
assert profile["frames"] >= 25 and 0 < profile["swing_fraction"] < 0.65
assert 0 < profile["stride_m"] < 0.3 and 0 < profile["lift_m"] < 0.15
assert len(profile["limbs"]) == 4
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]
mesh = bpy.data.objects[profile["mesh"]]
arm.animation_data_create()
arm.animation_data.action = None
for bone in arm.pose.bones:
    bone.location = (0, 0, 0)
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (1, 0, 0, 0)
    bone.scale = (1, 1, 1)
scene.frame_set(1)
bpy.context.view_layer.update()


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def local_axis(bone, world_axis):
    return bone.bone.matrix_local.to_quaternion().inverted() @ (
        arm.matrix_world.to_quaternion().inverted() @ world_axis
    )


targets = {}
levels = {}
level_rest = {}
rest = {}
phases = {}
for limb in profile["limbs"]:
    name = limb["name"]
    assert name not in targets and 0 <= limb["phase"] < 1
    lower = arm.pose.bones[f"{name}_lower"]
    paw = arm.pose.bones[f"{name}_paw"]
    target = bpy.data.objects.new(f"WB_gait_ankle_{name}", None)
    scene.collection.objects.link(target)
    target.location = arm.matrix_world @ lower.tail
    target.empty_display_size = 0.012
    ik = lower.constraints.new("IK")
    ik.name = "Gait ankle contact"
    ik.target = target
    ik.chain_count = 2
    ik.use_stretch = False
    level = bpy.data.objects.new(f"WB_gait_level_{name}", None)
    scene.collection.objects.link(level)
    level.rotation_mode = "QUATERNION"
    level.rotation_quaternion = (arm.matrix_world @ paw.matrix).to_quaternion()
    hold = paw.constraints.new("COPY_ROTATION")
    hold.name = "Gait level paw"
    hold.target = level
    hold.owner_space = hold.target_space = "WORLD"
    targets[name] = target
    levels[name] = level
    level_rest[name] = level.rotation_quaternion.copy()
    rest[name] = target.location.copy()
    phases[name] = limb["phase"]

root = arm.pose.bones["root"]
spine = arm.pose.bones["spine"]
pelvis = arm.pose.bones["pelvis"]
chest = arm.pose.bones["chest"]
head = arm.pose.bones["head"]
tail = arm.pose.bones["tail_1"]
action = bpy.data.actions.new(profile["action"])
action.use_fake_user = True
arm.animation_data.action = action
frames = profile["frames"]
swing = profile["swing_fraction"]
stride = profile["stride_m"]
lift = profile["lift_m"]
dynamics = profile.get("run_dynamics", {})
compression = float(dynamics.get("compression_m", 0))
flight_rise = float(dynamics.get("flight_rise_m", 0))
flight_tuck = float(dynamics.get("flight_tuck_m", 0))
flight_fore_retract = float(dynamics.get("flight_fore_retract_m", 0))
flight_hind_protract = float(dynamics.get("flight_hind_protract_m", 0))
flight_fore_extend = float(dynamics.get("flight_fore_extend_m", 0))
flight_hind_extend = float(dynamics.get("flight_hind_extend_m", 0))
has_extended_flight = ("flight_fore_extend_m" in dynamics or
                       "flight_hind_extend_m" in dynamics)
flight_stride_reduction = float(dynamics.get("flight_stride_reduction", 0))
flight_pitch_degrees = float(dynamics.get("flight_pitch_degrees", 0))
flight_windows = dynamics.get("flight_windows", [[0.25, 0.39], [0.75, 0.89]])
preload_windows = dynamics.get("preload_windows", [[0.13, 0.25], [0.63, 0.75]])
assert 0 <= compression <= 0.04 and 0 <= flight_rise <= 0.04
assert 0 <= flight_tuck <= 0.10
assert 0 <= flight_fore_retract <= 0.25
assert 0 <= flight_hind_protract <= 0.25
assert 0 <= flight_fore_extend <= 0.12
assert 0 <= flight_hind_extend <= 0.12
assert 0 <= flight_stride_reduction <= 0.6
assert 0 <= flight_pitch_degrees <= 12
assert len(flight_windows) == len(preload_windows) == 2
assert all(0 <= start < end <= 1 for start, end in flight_windows + preload_windows)


def pulse(t, start, end):
    return math.sin(math.pi * (t - start) / (end - start)) if start < t < end else 0


for frame in range(1, frames + 1):
    t = (frame - 1) / (frames - 1)
    # The diagonal swing overlaps twice per loop. Put the vertical apex and
    # tucked limbs inside those overlap windows, with compression just before.
    first_flight, second_flight = (pulse(t, *window) for window in flight_windows)
    flight = first_flight + second_flight
    preload = sum(pulse(t, *window) for window in preload_windows)
    root.location = local_axis(root, Vector((
        0,
        profile["body_sway_m"] * math.sin(2 * math.pi * t),
        profile["body_bob_m"] * (1 - math.cos(4 * math.pi * t)) / 2
        + flight_rise * flight - compression * preload,
    )))
    root.keyframe_insert(data_path="location", frame=frame)
    root.rotation_quaternion = Quaternion(
        local_axis(root, Vector((0, 1, 0))),
        math.radians(flight_pitch_degrees * (first_flight - second_flight)),
    )
    root.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for name, target in targets.items():
        phase = (t - phases[name]) % 1
        if phase < swing:
            progress = smoothstep(phase / swing)
            x = stride * (progress - 0.5)
            z = lift * math.sin(math.pi * phase / swing)
        else:
            progress = (phase - swing) / (1 - swing)
            x = stride * (0.5 - progress)
            z = 0
        is_front = name.startswith("front_")
        flight_fold_x = (
            (-flight_fore_retract if is_front else flight_hind_protract)
            * (first_flight if has_extended_flight else flight)
            + ((flight_fore_extend if is_front else -flight_hind_extend)
               * second_flight if has_extended_flight else 0)
        )
        target.location = rest[name] + Vector((
            x * (1 - flight_stride_reduction * flight) + flight_fold_x,
            (1 if name.endswith("l") else -1) *
            (-0.035 if is_front else 0.035) * first_flight,
            z + flight_tuck * flight,
        ))
        target.keyframe_insert(data_path="location", frame=frame)
        paw_angle = ((-38 if is_front else 38) * first_flight
                     + (22 if is_front else -22) * second_flight)
        level = levels[name]
        level.rotation_quaternion = (
            Quaternion(Vector((0, 1, 0)), math.radians(paw_angle)) @
            level_rest[name]
        )
        level.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    sway = math.sin(2 * math.pi * t)
    pitch = math.sin(4 * math.pi * t)
    spine.rotation_quaternion = (
        Quaternion(local_axis(spine, Vector((0, 1, 0))),
                   math.radians(profile["spine_pitch_degrees"] * pitch)) @
        Quaternion(local_axis(spine, Vector((0, 0, 1))),
                   math.radians(profile["spine_yaw_degrees"] * sway))
    )
    pelvis.rotation_quaternion = Quaternion(
        local_axis(pelvis, Vector((0, 1, 0))),
        math.radians(-8 * first_flight + 8 * second_flight),
    )
    spine.rotation_quaternion = (
        spine.rotation_quaternion @ Quaternion(
            local_axis(spine, Vector((0, 1, 0))),
            math.radians(15 * first_flight - 12 * second_flight),
        )
    )
    chest.rotation_quaternion = Quaternion(
        local_axis(chest, Vector((0, 1, 0))),
        math.radians(-8 * first_flight + 8 * second_flight),
    )
    for bone in (pelvis, chest):
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    pelvis.location = local_axis(pelvis, Vector((
        0.04 * first_flight - 0.02 * second_flight, 0, 0,
    )))
    chest.location = local_axis(chest, Vector((
        -0.11 * first_flight + 0.05 * second_flight, 0, 0,
    )))
    for bone in (pelvis, chest):
        bone.keyframe_insert(data_path="location", frame=frame)
    head.rotation_quaternion = Quaternion(
        local_axis(head, Vector((0, 1, 0))),
        math.radians(-profile["head_counter_degrees"] * pitch)
    )
    tail.rotation_quaternion = Quaternion(local_axis(tail, Vector((0, 0, 1))),
                                           math.radians(profile["tail_sway_degrees"] *
                                                        math.sin(2 * math.pi * t + 0.8)))
    for bone in (spine, head, tail):
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)

max_ankle_error = 0.0
worst_ankle = None
lowest_z = 10.0
first = last = None
first_vertices = last_vertices = None
max_lifts = {name: 0.0 for name in targets}
airborne_frames = []
for frame in range(1, frames + 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    ankles = {name: (arm.matrix_world @ arm.pose.bones[f"{name}_lower"].tail).copy()
              for name in targets}
    for name in targets:
        error = (ankles[name] - targets[name].location).length
        if error > max_ankle_error:
            max_ankle_error, worst_ankle = error, [frame, name]
    for name in targets:
        max_lifts[name] = max(max_lifts[name], ankles[name].z - rest[name].z)
    if all(ankles[name].z - rest[name].z > 0.01 for name in targets):
        airborne_frames.append(frame)
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in data.vertices]
    lowest_z = min(lowest_z, *(vertex.z for vertex in vertices))
    evaluated.to_mesh_clear()
    if frame == 1:
        first = ankles
        first_vertices = vertices
    if frame == frames:
        last = ankles
        last_vertices = vertices

seam = max((last[name] - first[name]).length for name in targets)
mesh_seam = max((end - start).length for start, end
                in zip(first_vertices, last_vertices))
apex_offsets = []
for start, end in flight_windows:
    apex_frame = 1 + round((start + end) * (frames - 1) / 2)
    scene.frame_set(apex_frame)
    bpy.context.view_layer.update()
    apex_offsets.append({
        "frame": apex_frame,
        "paw_x_from_rest_m": {name: round(target.location.x - rest[name].x, 6)
                              for name, target in targets.items()},
        "hind_minus_front_paw_x_m": round(
            (arm.matrix_world @ arm.pose.bones["hind_l_lower"].tail).x -
            (arm.matrix_world @ arm.pose.bones["front_l_lower"].tail).x, 6),
        "shoulder_hip_span_x_m": round(
            (arm.matrix_world @ arm.pose.bones["front_l_upper"].head).x -
            (arm.matrix_world @ arm.pose.bones["hind_l_upper"].head).x, 6),
    })
report = {"source": str(source), "profile": str(profile_path),
          "action": action.name, "bones": len(arm.data.bones),
          "frames": [1, frames], "root_advance_m": 0.0,
          "loop_seam_m": round(seam, 6),
          "mesh_loop_seam_m": round(mesh_seam, 6),
          "max_ankle_error_m": round(max_ankle_error, 6),
          "worst_ankle": worst_ankle,
          "max_lift_m": {name: round(value, 6) for name, value in max_lifts.items()},
          "airborne_frames": airborne_frames,
          "flight_apex_paw_offsets": apex_offsets,
          "run_dynamics": dynamics,
          "lowest_mesh_z_m": round(lowest_z, 6),
          "status": "visual_rejected_gather_probe"}
assert max_ankle_error < 0.002 and seam < 0.001, report
assert mesh_seam < 0.002, report
assert all(value > lift * 0.8 for value in max_lifts.values()), report
assert lowest_z >= profile["floor_z_m"] - 0.015, report
scene.frame_start = 1
scene.frame_end = frames
scene.render.fps = profile["fps"]
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("LOOPING_GAIT " + json.dumps(report))
