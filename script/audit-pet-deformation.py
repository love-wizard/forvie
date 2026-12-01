"""Rank skin stretch in a posed Blender pet against a neutral frame.

Usage: blender -b --python script/audit-pet-deformation.py -- SOURCE.blend REPORT.json [NEUTRAL_FRAME POSE_FRAME]
The report keeps vertex IDs and their weights so a skin repair can target the
actual damaged surface instead of reducing every animation amplitude.
"""

import json
import sys
from pathlib import Path

import bpy


arguments = sys.argv[sys.argv.index("--") + 1:]
source, output = map(Path, arguments[:2])
neutral_frame, pose_frame = map(int, arguments[2:4]) if len(arguments) >= 4 else (1, 16)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
armatures = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
assert len(armatures) == 1, [obj.name for obj in armatures]
armature = armatures[0]
skinned = [obj for obj in bpy.data.objects if obj.type == "MESH" and any(
    modifier.type == "ARMATURE" and modifier.object == armature for modifier in obj.modifiers
)]
assert len(skinned) == 1, [obj.name for obj in skinned]
body = skinned[0]


def evaluated_vertices(frame):
    scene.frame_set(frame)
    evaluated = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    points = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    return points


neutral = evaluated_vertices(neutral_frame)
posed = evaluated_vertices(pose_frame)
assert len(neutral) == len(posed) == len(body.data.vertices)

neighbors = [[] for _ in neutral]
for edge in body.data.edges:
    a, b = edge.vertices
    neighbors[a].append(b)
    neighbors[b].append(a)
component_of = [-1] * len(neutral)
component_sizes = []
for start in range(len(neutral)):
    if component_of[start] >= 0:
        continue
    component = len(component_sizes)
    pending = [start]
    component_of[start] = component
    size = 0
    while pending:
        current = pending.pop()
        size += 1
        for neighbor in neighbors[current]:
            if component_of[neighbor] < 0:
                component_of[neighbor] = component
                pending.append(neighbor)
    component_sizes.append(size)


def vertex_weights(index):
    return sorted((
        {"bone": body.vertex_groups[item.group].name, "weight": round(item.weight, 5)}
        for item in body.data.vertices[index].groups
    ), key=lambda item: -item["weight"])


edges = []
for edge in body.data.edges:
    a, b = edge.vertices
    before = (neutral[a] - neutral[b]).length
    if before < 0.005:
        continue
    after = (posed[a] - posed[b]).length
    ratio = after / before
    midpoint = (body.data.vertices[a].co + body.data.vertices[b].co) * 0.5
    edges.append({
        "vertices": [a, b],
        "component": component_of[a],
        "rest_midpoint": [round(axis, 5) for axis in midpoint],
        "neutral_length_m": round(before, 6),
        "posed_length_m": round(after, 6),
        "stretch_ratio": round(ratio, 5),
        "delta_m": round(after - before, 6),
    })

edges.sort(key=lambda item: item["stretch_ratio"], reverse=True)
worst = edges[:30]
for edge in worst:
    edge["weights"] = {str(index): vertex_weights(index) for index in edge["vertices"]}

report = {
    "source": str(source),
    "mesh": body.name,
    "armature": armature.name,
    "neutral_frame": neutral_frame,
    "pose_frame": pose_frame,
    "vertex_count": len(neutral),
    "component_count": len(component_sizes),
    "component_sizes": component_sizes,
    "measured_edges": len(edges),
    "stretch_over_1_5": sum(edge["stretch_ratio"] > 1.5 for edge in edges),
    "stretch_over_2": sum(edge["stretch_ratio"] > 2 for edge in edges),
    "max_stretch_ratio": worst[0]["stretch_ratio"],
    "worst_edges": worst,
}
output.write_text(json.dumps(report, indent=2) + "\n")
print("DEFORMATION_AUDIT " + json.dumps({
    "max_stretch_ratio": report["max_stretch_ratio"],
    "stretch_over_2": report["stretch_over_2"],
    "report": str(output),
}))
