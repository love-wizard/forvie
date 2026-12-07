"""Audit every frame of one skinned pet clip against its neutral frame.

Usage: blender -b --python-exit-code 1 --python \
  script/audit-pet-deformation-series.py -- SOURCE.blend REPORT.json [FIRST LAST]
"""

import json
import sys
from pathlib import Path

import bpy


args = sys.argv[sys.argv.index("--") + 1:]
source, output = map(Path, args[:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
first, last = map(int, args[2:4]) if len(args) >= 4 else (
    scene.frame_start, scene.frame_end)
assert 1 <= first < last
meshes = [obj for obj in bpy.data.objects if obj.type == "MESH" and any(
    modifier.type == "ARMATURE" for modifier in obj.modifiers)]
assert len(meshes) == 1, [obj.name for obj in meshes]
mesh = meshes[0]


def evaluated(frame):
    scene.frame_set(frame)
    object_copy = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = object_copy.to_mesh()
    positions = [object_copy.matrix_world @ vertex.co for vertex in data.vertices]
    object_copy.to_mesh_clear()
    return positions


neutral = evaluated(first)
edges = [(a, b, length) for edge in mesh.data.edges
         for a, b in [edge.vertices]
         if (length := (neutral[a] - neutral[b]).length) >= 0.005]
frames = {}
for frame in range(first, last + 1):
    posed = evaluated(frame)
    ranked = sorted((((posed[a] - posed[b]).length / length, a, b)
                     for a, b, length in edges), reverse=True)
    frames[str(frame)] = {
        "stretch_over_2": sum(ratio > 2 for ratio, _, _ in ranked),
        "max_stretch_ratio": round(ranked[0][0], 5),
        "worst_edge": [ranked[0][1], ranked[0][2]],
    }
worst = max(frames, key=lambda key: frames[key]["max_stretch_ratio"])
report = {"source": str(source), "first_frame": first, "last_frame": last,
          "vertex_count": len(neutral), "measured_edges": len(edges),
          "worst_frame": int(worst),
          "max_stretch_ratio": frames[worst]["max_stretch_ratio"],
          "max_stretch_over_2": max(item["stretch_over_2"] for item in frames.values()),
          "frames": frames}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2) + "\n")
print("PET_DEFORMATION_SERIES " + json.dumps({
    "worst_frame": report["worst_frame"],
    "max_stretch_ratio": report["max_stretch_ratio"],
    "max_stretch_over_2": report["max_stretch_over_2"],
}))
