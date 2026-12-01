"""Measure chest movement and skin distortion through a Blender walk action.

blender -b --python script/audit-walk-chest.py -- walk.blend profile.json report.json
The region is selected from the undeformed mesh using profile.chest_region.
"""

import json
import sys
from pathlib import Path

import bpy


source, profile_path, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
profile = json.loads(profile_path.read_text())
region = profile["chest_region"]
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
mesh = bpy.data.objects[profile["mesh"]]
arm = bpy.data.objects[profile["armature"]]
bone = arm.pose.bones[region["bone"]]
indices = []
for vertex in mesh.data.vertices:
    point = mesh.matrix_world @ vertex.co
    if (region["x_min"] <= point.x <= region["x_max"] and
            abs(point.y) <= region["y_abs_max"] and
            region["z_min"] <= point.z <= region["z_max"]):
        indices.append(vertex.index)
assert len(indices) >= region["min_vertices"], len(indices)

baseline_world = baseline_local = None
max_world = max_local = 0.0
worst_world = worst_local = None
for frame in range(scene.frame_start, scene.frame_end + 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    chest_inverse = (arm.matrix_world @ bone.matrix).inverted()
    world = [evaluated.matrix_world @ data.vertices[index].co for index in indices]
    local = [chest_inverse @ point for point in world]
    evaluated.to_mesh_clear()
    if baseline_world is None:
        baseline_world, baseline_local = world, local
    for index, point, original in zip(indices, world, baseline_world):
        difference = (point - original).length
        if difference > max_world:
            max_world, worst_world = difference, [frame, index]
    for index, point, original in zip(indices, local, baseline_local):
        difference = (point - original).length
        if difference > max_local:
            max_local, worst_local = difference, [frame, index]

report = {"source": str(source), "profile": str(profile_path),
          "region_vertices": len(indices),
          "chest_world_excursion_m": round(max_world, 6),
          "chest_skin_distortion_m": round(max_local, 6),
          "worst_world": worst_world, "worst_skin": worst_local}
output.write_text(json.dumps(report, indent=2) + "\n")
print("WALK_CHEST " + json.dumps(report))
