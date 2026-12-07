"""Make editable walk-start and walk-stop IK candidates from one gait cycle.

blender -b --python script/build-gait-transitions.py -- gait.blend profile.json output_prefix

The exported actions share the gait's first/last pose. Review grounded paw motion
before baking or shipping either transition.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


source, profile_path, output_prefix = map(Path, sys.argv[sys.argv.index("--") + 1:])
profile = json.loads(profile_path.read_text())
transition_version = int(profile.get("transition_version", 2))
assert transition_version >= 1
frames = profile["frames"]
names = [limb["name"] for limb in profile["limbs"]]
assert frames >= 25 and len(names) == 4
phases = {limb["name"]: limb["phase"] for limb in profile["limbs"]}
swing = profile["swing_fraction"]
duration = (frames - 1) / profile["fps"]
visual_speed = profile["stride_m"] / ((1 - swing) * duration)


def smoothstep(value):
    return value * value * (3 - 2 * value)


def build(kind):
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
    scene = bpy.context.scene
    arm = bpy.data.objects[profile["armature"]]
    mesh = bpy.data.objects[profile["mesh"]]
    targets = {name: bpy.data.objects[f"WB_gait_ankle_{name}"] for name in names}
    bones = {name: arm.pose.bones[name] for name in ("root", "spine", "head", "tail_1")}
    assert arm.animation_data and arm.animation_data.action
    assert arm.animation_data.action.name == profile["action"]

    full_target_positions = {name: [] for name in names}
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
        for name in names:
            full_target_positions[name].append(targets[name].location.copy())
    samples = []
    source_gait_vertices = None
    scene.frame_set(1)
    source_gait_targets = {name: targets[name].location.copy() for name in names}
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    source_gait_vertices = [evaluated.matrix_world @ vertex.co
                            for vertex in data.vertices]
    evaluated.to_mesh_clear()
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
        samples.append({
            "targets": {name: targets[name].location.copy() for name in names},
            "root": bones["root"].location.copy(),
            "rotations": {name: bones[name].rotation_quaternion.copy()
                          for name in ("spine", "head", "tail_1")},
        })
    rest = {}
    for name in names:
        positions = full_target_positions[name]
        rest[name] = Vector(((min(p.x for p in positions) + max(p.x for p in positions)) / 2,
                             positions[0].y, min(p.z for p in positions)))
    travel_end = visual_speed * duration / 2

    def travel(t):
        integral = t ** 3 - 0.5 * t ** 4
        return visual_speed * duration * (integral if kind == "start" else t - integral)

    action_name = f"Walk{'Start' if kind == 'start' else 'Stop'}_v{transition_version}"
    arm.animation_data.action = bpy.data.actions.new(action_name)
    arm.animation_data.action.use_fake_user = True
    for name, target in targets.items():
        target.animation_data_create()
        target.animation_data.action = bpy.data.actions.new(f"{action_name}_ankle_{name}")
        target.animation_data.action.use_fake_user = True

    for index, sample in enumerate(samples):
        frame = index + 1
        t = index / (frames - 1)
        weight = smoothstep(t) if kind == "start" else 1 - smoothstep(t)
        for name, target in targets.items():
            initial_x = rest[name].x if kind == "start" else source_gait_targets[name].x
            final_local_x = source_gait_targets[name].x if kind == "start" else rest[name].x
            final_world_x = travel_end + final_local_x
            phase = phases[name]
            if t <= phase:
                world_x, z = initial_x, rest[name].z
            elif t >= phase + swing:
                world_x, z = final_world_x, rest[name].z
            else:
                progress = (t - phase) / swing
                world_x = initial_x + (final_world_x - initial_x) * smoothstep(progress)
                z = rest[name].z + profile["lift_m"] * math.sin(math.pi * progress) * (
                    0.35 + 0.65 * weight
                )
            target.location = Vector((world_x - travel(t), rest[name].y, z))
            target.keyframe_insert(data_path="location", frame=frame)
        bones["root"].location = sample["root"] * weight
        bones["root"].keyframe_insert(data_path="location", frame=frame)
        for name in ("spine", "head", "tail_1"):
            bones[name].rotation_mode = "QUATERNION"
            bones[name].rotation_quaternion = Quaternion().slerp(
                sample["rotations"][name], weight
            )
            bones[name].keyframe_insert(data_path="rotation_quaternion", frame=frame)

    max_ankle_error = 0.0
    lowest_z = math.inf
    endpoints = {}
    grounded_drift = {name: 0.0 for name in names}
    previous = None
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        ankles = {name: (arm.matrix_world @ arm.pose.bones[f"{name}_lower"].tail).copy()
                  for name in names}
        for name, ankle in ankles.items():
            max_ankle_error = max(max_ankle_error,
                                  (ankle - targets[name].location).length)
            if previous and ankle.z <= rest[name].z + 0.005 and previous[name].z <= rest[name].z + 0.005:
                grounded_drift[name] += abs(ankle.x - previous[name].x)
        previous = ankles
        evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        data = evaluated.to_mesh()
        vertices = [evaluated.matrix_world @ vertex.co for vertex in data.vertices]
        evaluated.to_mesh_clear()
        lowest_z = min(lowest_z, *(vertex.z for vertex in vertices))
        if frame in (1, frames):
            endpoints[frame] = vertices

    neutral_frame = 1 if kind == "start" else frames
    gait_frame = frames if kind == "start" else 1
    scene.frame_set(neutral_frame)
    neutral_ankle_error = max(
        (targets[name].location - rest[name]).length for name in names
    )
    scene.frame_set(gait_frame)
    gait_target_seam = max(
        (targets[name].location - source_gait_targets[name]).length
        for name in names
    )
    gait_mesh_seam = max((actual - expected).length
                         for actual, expected in zip(endpoints[gait_frame],
                                                     source_gait_vertices))
    report = {
        "source": str(source), "profile": str(profile_path),
        "action": action_name, "frames": [1, frames],
        "planned_root_advance_m": round(travel_end, 6),
        "visual_loop_speed_mps": round(visual_speed, 6),
        "max_ankle_error_m": round(max_ankle_error, 6),
        "lowest_mesh_z_m": round(lowest_z, 6),
        "grounded_paw_travel_m": {name: round(value, 6)
                                  for name, value in grounded_drift.items()},
        "gait_target_seam_m": round(gait_target_seam, 6),
        "gait_mesh_seam_m": round(gait_mesh_seam, 6),
        "neutral_ankle_error_m": round(neutral_ankle_error, 6),
        "status": "editable_transition_visual_review_required",
    }
    assert max_ankle_error < 0.002, report
    assert lowest_z >= profile["floor_z_m"] - 0.015, report
    assert gait_target_seam < 0.001, report
    assert gait_mesh_seam < 0.002, report
    assert neutral_ankle_error < 0.001, report
    scene.frame_start, scene.frame_end = 1, frames
    scene.render.fps = profile["fps"]
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    output = output_prefix.with_name(output_prefix.name + "-" + kind)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.with_suffix(".blend").resolve()))
    output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print("GAIT_TRANSITION " + json.dumps(report))


for transition in ("start", "stop"):
    build(transition)
