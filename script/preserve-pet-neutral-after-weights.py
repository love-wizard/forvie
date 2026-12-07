"""Restore a reference skinned pose after an isolated vertex-weight edit.

Usage: blender -b --python-exit-code 1 --python \
  script/preserve-pet-neutral-after-weights.py -- ORIGINAL.blend EDITED.blend \
  OUTPUT.blend [FRAME]

Only vertices with changed weights are adjusted. The same local offset is
applied to every Shape Key so their relative deformation is preserved.
This corrects one reference pose, not every action; review bent poses anew.
"""

import json
import sys
from pathlib import Path

import bpy


args = sys.argv[sys.argv.index("--") + 1:]
original, edited, output = map(Path, args[:3])
frame = int(args[3]) if len(args) > 3 else 1


def skinned_mesh():
    meshes = [obj for obj in bpy.data.objects if obj.type == "MESH" and any(
        modifier.type == "ARMATURE" for modifier in obj.modifiers)]
    assert len(meshes) == 1, [obj.name for obj in meshes]
    return meshes[0]


def points(mesh):
    bpy.context.scene.frame_set(frame)
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    result = [evaluated.matrix_world @ vertex.co for vertex in data.vertices]
    evaluated.to_mesh_clear()
    return result


def weights(mesh):
    names = {group.index: group.name for group in mesh.vertex_groups}
    return [{names[item.group]: item.weight for item in vertex.groups
             if item.weight > 1e-8} for vertex in mesh.data.vertices]


bpy.ops.wm.open_mainfile(filepath=str(original.resolve()))
reference_mesh = skinned_mesh()
reference_points = points(reference_mesh)
reference_weights = weights(reference_mesh)
reference_keys = [key.name for key in reference_mesh.data.shape_keys.key_blocks]

bpy.ops.wm.open_mainfile(filepath=str(edited.resolve()))
mesh = skinned_mesh()
assert len(mesh.data.vertices) == len(reference_points)
keys = mesh.data.shape_keys.key_blocks
assert [key.name for key in keys] == reference_keys
candidate_weights = weights(mesh)
changed = [index for index, (before, after) in enumerate(zip(
    reference_weights, candidate_weights)) if any(
        abs(before.get(name, 0) - after.get(name, 0)) > 1e-7
        for name in before.keys() | after.keys())]
assert changed, "no edited weights to preserve"
shape_deltas = {(key.name, index): (key.data[index].co - keys[0].data[index].co).copy()
                for key in list(keys)[1:] for index in changed}
before_points = points(mesh)
before_error = max((a - b).length for a, b in zip(reference_points, before_points))
inverse_world = mesh.matrix_world.to_3x3().inverted()
iterations = 0
for iteration in range(12):
    current = points(mesh)
    error = max((reference_points[index] - current[index]).length for index in changed)
    if error < 0.000003:
        break
    for index in changed:
        correction = inverse_world @ (reference_points[index] - current[index])
        for key in keys:
            key.data[index].co += correction
    mesh.data.update()
    bpy.context.view_layer.update()
    iterations = iteration + 1
after_points = points(mesh)
after_error = max((a - b).length for a, b in zip(reference_points, after_points))
assert after_error < 0.000005, after_error
shape_delta_error = max(((key.data[index].co - keys[0].data[index].co)
                         - shape_deltas[(key.name, index)]).length
                        for key in list(keys)[1:] for index in changed) if len(keys) > 1 else 0
assert shape_delta_error < 0.000001, shape_delta_error
output.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
report = {"reference": str(original), "edited": str(edited), "frame": frame,
          "changed_vertices": len(changed), "iterations": iterations,
          "neutral_max_error_before_m": round(before_error, 7),
          "neutral_max_error_after_m": round(after_error, 7),
          "relative_shape_max_error_m": round(shape_delta_error, 7),
          "status": "reference_pose_preserved_bent_review_required"}
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("PET_NEUTRAL_PRESERVE " + json.dumps(report))
