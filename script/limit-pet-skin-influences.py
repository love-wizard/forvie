"""Probe four-joint skinning on an editable Blender pet.

Usage: blender -b --python script/limit-pet-skin-influences.py -- SOURCE.blend TARGET.blend REPORT.json
Save a separate editable asset and compare its evaluated mesh with the source
at every animation frame. Never silently replace the approved mother asset.
"""

import json
import sys
from pathlib import Path

import bpy


source, target, report_path = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
armatures = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
assert len(armatures) == 1
armature = armatures[0]
skinned = [obj for obj in bpy.data.objects if obj.type == "MESH" and any(
    modifier.type == "ARMATURE" and modifier.object == armature for modifier in obj.modifiers
)]
assert len(skinned) == 1
body = skinned[0]


def evaluated_points(frame):
    scene.frame_set(frame)
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    return points


frames = range(scene.frame_start, scene.frame_end + 1)
before = {frame: evaluated_points(frame) for frame in frames}
changed_vertices = 0
max_original_influences = 0
removed_mass = 0.0
for vertex in body.data.vertices:
    influences = sorted(((item.group, item.weight) for item in vertex.groups
                         if item.weight > 0), key=lambda item: -item[1])
    max_original_influences = max(max_original_influences, len(influences))
    if len(influences) <= 4:
        continue
    changed_vertices += 1
    keep, discard = influences[:4], influences[4:]
    removed_mass += sum(weight for _, weight in discard)
    for group, _ in discard:
        body.vertex_groups[group].remove([vertex.index])
    total = sum(weight for _, weight in keep)
    for group, weight in keep:
        body.vertex_groups[group].add([vertex.index], weight / total, "REPLACE")

worst = {"frame": None, "vertex": None, "delta_m": 0.0}
frame_max = {}
for frame in frames:
    after = evaluated_points(frame)
    assert len(after) == len(before[frame])
    for index, (original, limited) in enumerate(zip(before[frame], after)):
        delta = (original - limited).length
        if delta > worst["delta_m"]:
            worst = {"frame": frame, "vertex": index, "delta_m": delta}
        frame_max[frame] = max(frame_max.get(frame, 0.0), delta)

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
report = {
    "source": str(source), "target": str(target),
    "frames": [scene.frame_start, scene.frame_end],
    "vertex_count": len(body.data.vertices),
    "changed_vertices": changed_vertices,
    "max_original_influences": max_original_influences,
    "removed_weight_mass": removed_mass,
    "max_mesh_delta_m": worst,
    "frame_max_delta_m": {str(frame): delta for frame, delta in frame_max.items()},
    "status": "diagnostic_candidate_only",
}
report_path.write_text(json.dumps(report, indent=2) + "\n")
print("LIMIT_INFLUENCES " + json.dumps({
    "changed_vertices": changed_vertices,
    "max_original_influences": max_original_influences,
    "max_mesh_delta_m": worst,
}))
