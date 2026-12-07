"""Compile semantic quadruped motion curves onto a pet's Blender armature.

Usage: blender -b --python script/compile-pet-motions.py -- \
       source.blend pet-profile.json motion-recipe.json output.blend

The compiler performs structural gates. A passing report still needs visual
review in the target renderer before any clip is promoted to the app.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


source_path, profile_path, recipe_path, output_path = map(
    Path, sys.argv[sys.argv.index("--") + 1:]
)
profile = json.loads(profile_path.read_text())
recipe = json.loads(recipe_path.read_text())
assert profile["schema"] == recipe["schema"] == 1
assert recipe["fps"] > 0
bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
scene = bpy.context.scene
scene.render.fps = recipe["fps"]
arm = bpy.data.objects[profile["armature"]]
mesh = bpy.data.objects[profile["mesh"]]
assert arm.type == "ARMATURE" and mesh.type == "MESH"
bone_map = profile["bone_map"]
channels = recipe["channels"]
channel_kinds = recipe.get("channel_kinds", {})
scales = profile.get("channel_scale", {})
gates = profile["structural_gates"]
protected_regions = []
for region in profile.get("protected_regions", []):
    minimum, maximum = region["bounds_min"], region["bounds_max"]
    assert len(minimum) == len(maximum) == 3
    indices = [vertex.index for vertex in mesh.data.vertices
               if all(low <= value <= high for value, low, high
                      in zip(vertex.co, minimum, maximum))]
    assert indices, region["name"]
    protected_regions.append((region, indices))
axis_vectors = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)),
                "z": Vector((0, 0, 1))}
assert set(scales) <= set(channels)
assert set(channel_kinds) <= set(channels)
assert set(channel_kinds.values()) <= {"rotation", "translation"}
for field, targets in channels.items():
    assert targets, field
    for alias, axis, gain in targets:
        assert alias in bone_map and bone_map[alias] in arm.pose.bones, (field, alias)
        assert axis in axis_vectors and math.isfinite(gain), (field, axis, gain)


def reset_pose():
    for bone in arm.pose.bones:
        bone.location = (0, 0, 0)
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.scale = (1, 1, 1)


def apply_key(fields, values, frame):
    # Dict insertion order preserves each clip's rotation order. That matters
    # when a head pitches and yaws in the same pose.
    angles = {}
    offsets = {}
    for field, value in zip(fields, values):
        assert math.isfinite(value), (field, frame, value)
        multiplier = float(scales.get(field, 1.0))
        assert math.isfinite(multiplier) and multiplier > 0
        for alias, axis, gain in channels[field]:
            name = bone_map[alias]
            if channel_kinds.get(field, "rotation") == "translation":
                rest_inverse = arm.data.bones[name].matrix_local.to_quaternion().inverted()
                offsets[name] = offsets.get(name, Vector()) + (
                    rest_inverse @ axis_vectors[axis]
                ) * (value * multiplier * gain)
            else:
                per_axis = angles.setdefault(name, {})
                per_axis[axis] = per_axis.get(axis, 0.0) + value * multiplier * gain
    for name, per_axis in angles.items():
        bone = arm.pose.bones[name]
        rest_inverse = arm.data.bones[name].matrix_local.to_quaternion().inverted()
        rotation = Quaternion()
        for axis, degrees in per_axis.items():
            rotation @= Quaternion(rest_inverse @ axis_vectors[axis],
                                   math.radians(degrees))
        bone.rotation_quaternion = rotation
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for name, offset in offsets.items():
        bone = arm.pose.bones[name]
        bone.location = offset
        bone.keyframe_insert(data_path="location", frame=frame)
    return set(angles), set(offsets)


def paw_positions():
    return {alias: arm.matrix_world @ arm.pose.bones[bone_map[alias]].tail
            for alias in profile["paw_bones"]}


def mesh_sample():
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated_mesh = evaluated.to_mesh()
    positions = [evaluated.matrix_world @ vertex.co
                 for vertex in evaluated_mesh.vertices]
    evaluated.to_mesh_clear()
    ground = profile["ground_z_m"]
    allowance = gates["ground_penetration_m"]
    return {"minimum_world_z_m": round(min(point.z for point in positions), 6),
            "vertices_below_ground_allowance": sum(
                point.z < ground - allowance for point in positions
            )}, positions


arm.animation_data_create()
report = {"source": str(source_path), "profile": str(profile_path),
          "recipe": str(recipe_path), "bones": len(arm.data.bones),
          "triangles": sum(len(face.vertices) - 2 for face in mesh.data.polygons),
          "clips": {}, "status": "structural_pass_visual_review_required"}
names = set()
for clip in recipe["clips"]:
    name = clip["name"]
    assert name not in names
    names.add(name)
    assert clip["role"] in {"planted_loop", "free_transition"}
    fields = clip["fields"]
    assert fields and len(set(fields)) == len(fields)
    assert set(fields) <= set(channels)
    keys = clip["keys"]
    assert len(keys) >= 2
    frames = [key[0] for key in keys]
    assert frames == sorted(set(frames)) and frames[0] >= 1
    assert all(len(key) == len(fields) + 1 for key in keys)
    review_frames = clip["review_frames"]
    assert review_frames == sorted(set(review_frames))
    assert len(review_frames) >= 3
    assert review_frames[0] == frames[0] and review_frames[-1] == frames[-1]
    action_name = profile["asset_prefix"] + "_" + name
    assert action_name not in bpy.data.actions, action_name
    reset_pose()
    action = bpy.data.actions.new(action_name)
    action.use_fake_user = True
    arm.animation_data.action = action
    touched = set()
    translated = set()
    for frame, *values in keys:
        scene.frame_set(frame)
        rotated_at_key, translated_at_key = apply_key(fields, values, frame)
        touched |= rotated_at_key
        translated |= translated_at_key

    sample_frames = set(frames)
    sample_frames.update((a + b) // 2 for a, b in zip(frames, frames[1:]))
    sample_frames.update(frame for region, _ in protected_regions
                         if region["clip"] == name for frame in region["frames"])
    samples = {}
    first_rotations = None
    first_locations = None
    first_paws = None
    first_vertices = None
    max_paw_drift = 0.0
    max_vertex_displacement = 0.0
    max_rotation_by_bone = {name: 0.0 for name in touched}
    max_translation_by_bone = {name: 0.0 for name in translated}
    protected_samples = {}
    for frame in sorted(sample_frames):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        rotations = {bone: arm.pose.bones[bone].rotation_quaternion.copy()
                     for bone in touched}
        locations = {bone: arm.pose.bones[bone].location.copy()
                     for bone in translated}
        for bone, rotation in rotations.items():
            max_rotation_by_bone[bone] = max(
                max_rotation_by_bone[bone], math.degrees(rotation.angle)
            )
        for bone, location in locations.items():
            max_translation_by_bone[bone] = max(
                max_translation_by_bone[bone], location.length
            )
        paws = paw_positions()
        floor, vertices = mesh_sample()
        if frame == frames[0]:
            first_rotations = rotations
            first_locations = locations
            first_paws = paws
            first_vertices = vertices
        assert all(math.isfinite(value)
                   for bone in arm.pose.bones for row in bone.matrix for value in row)
        drift = max((position - first_paws[alias]).length
                    for alias, position in paws.items())
        max_paw_drift = max(max_paw_drift, drift)
        vertex_displacement = max(
            (point - start).length for point, start in zip(vertices, first_vertices)
        )
        max_vertex_displacement = max(max_vertex_displacement, vertex_displacement)
        for region, indices in protected_regions:
            if region["clip"] != name or frame not in region["frames"]:
                continue
            displacement = max((vertices[index] - first_vertices[index]).length
                               for index in indices)
            assert displacement <= region["max_displacement_m"], (
                name, region["name"], frame, displacement
            )
            protected_samples.setdefault(region["name"], {})[str(frame)] = round(
                displacement, 6
            )
        samples[str(frame)] = {"paw_drift_m": round(drift, 7),
                               "max_vertex_displacement_m": round(vertex_displacement, 6),
                               **floor}
    scene.frame_set(frames[-1])
    loop_error = max((math.degrees(first_rotations[name].rotation_difference(
        arm.pose.bones[name].rotation_quaternion).angle) for name in touched), default=0.0)
    loop_translation_error = max((
        (first_locations[name] - arm.pose.bones[name].location).length
        for name in translated
    ), default=0.0)
    if clip["role"] == "planted_loop":
        assert loop_error <= gates["loop_rotation_error_degrees"], (name, loop_error)
        assert loop_translation_error <= gates.get("loop_translation_error_m", 0.001), (
            name, loop_translation_error
        )
        assert max_paw_drift <= gates["planted_paw_drift_m"], (name, max_paw_drift)
        assert all(sample["vertices_below_ground_allowance"] == 0
                   for sample in samples.values()), (name, samples)
    assert max_vertex_displacement >= clip.get("min_visible_displacement_m", 0), (
        name, max_vertex_displacement
    )
    report["clips"][name] = {
        "action": action_name, "role": clip["role"],
        "frames": [frames[0], frames[-1]],
        "keyframes": len(frames), "review_frames": review_frames,
        "touched_bones": sorted(touched | translated),
        "loop_error_degrees": round(loop_error, 6),
        "loop_translation_error_m": round(loop_translation_error, 7),
        "max_paw_drift_m": round(max_paw_drift, 7),
        "max_vertex_displacement_m": round(max_vertex_displacement, 6),
        "protected_region_displacement_m": protected_samples,
        "max_rotation_degrees": {
            bone: round(value, 6) for bone, value in max_rotation_by_bone.items()
        },
        "max_translation_m": {
            bone: round(value, 6) for bone, value in max_translation_by_bone.items()
        },
        "samples": samples,
    }

scene.frame_start = 1
scene.frame_end = max(clip["frames"][1] for clip in report["clips"].values())
arm.animation_data.action = bpy.data.actions[
    profile["asset_prefix"] + "_" + recipe["clips"][0]["name"]
]
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output_path.resolve()))
output_path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("PET_MOTION_COMPILE " + json.dumps({
    "clips": list(report["clips"]), "status": report["status"]
}))
