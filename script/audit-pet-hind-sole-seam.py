"""Measure the rejected hind-sole weight fix at its deformation boundary.

blender -b --python script/audit-pet-hind-sole-seam.py -- SOURCE.blend FIXED.blend REPORT.json
This is diagnostic evidence, not an asset repair or approval.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


source, fixed, output = map(Path, sys.argv[sys.argv.index("--") + 1:])


def inspect(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()))
    mesh = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
    arm = mesh.parent
    arm.animation_data_create()
    arm.animation_data.action = None
    for bone in arm.pose.bones:
        bone.location = (0, 0, 0)
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.scale = (1, 1, 1)
    weights = [{mesh.vertex_groups[item.group].name: item.weight
                for item in vertex.groups} for vertex in mesh.data.vertices]
    rest = [tuple(vertex.co) for vertex in mesh.data.vertices]
    edges = [tuple(edge.vertices) for edge in mesh.data.edges]
    for side in ("l", "r"):
        bone = arm.pose.bones[f"front_{side}_upper"]
        axis = bone.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 1, 0))
        bone.rotation_quaternion = Quaternion(axis, math.radians(35))
    bpy.context.view_layer.update()
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    positions = [tuple(evaluated.matrix_world @ vertex.co)
                 for vertex in evaluated.to_mesh().vertices]
    evaluated.to_mesh_clear()
    return rest, weights, edges, positions


source_rest, source_weights, source_edges, source_pos = inspect(source)
fixed_rest, fixed_weights, fixed_edges, fixed_pos = inspect(fixed)
assert source_rest == fixed_rest and source_edges == fixed_edges
changed = {i for i, (a, b) in enumerate(zip(source_weights, fixed_weights)) if a != b}
boundary = [edge for edge in source_edges if (edge[0] in changed) != (edge[1] in changed)]
records = []
for a, b in boundary:
    before = math.dist(source_pos[a], source_pos[b])
    after = math.dist(fixed_pos[a], fixed_pos[b])
    rest = math.dist(source_rest[a], source_rest[b])
    records.append({"edge": [a, b], "rest_m": rest,
                    "source_bent_m": before, "fixed_bent_m": after,
                    "fixed_to_source_ratio": after / max(before, 1e-12),
                    "fixed_to_rest_ratio": after / max(rest, 1e-12),
                    "source_weights": [source_weights[a], source_weights[b]],
                    "fixed_weights": [fixed_weights[a], fixed_weights[b]]})
records.sort(key=lambda row: row["fixed_to_source_ratio"], reverse=True)
report = {"source": str(source), "fixed": str(fixed),
          "changed_vertices": len(changed), "boundary_edges": len(boundary),
          "worst_edges": records[:20],
          "max_fixed_to_source_ratio": records[0]["fixed_to_source_ratio"] if records else 0,
          "max_fixed_to_rest_ratio": max((row["fixed_to_rest_ratio"] for row in records), default=0)}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2) + "\n")
print("HIND_SOLE_SEAM " + json.dumps({key: value for key, value in report.items()
                                        if key != "worst_edges"}))
