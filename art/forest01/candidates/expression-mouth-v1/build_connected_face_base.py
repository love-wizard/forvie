"""Weld the Forest Spirit body, eye/cheek and mouth panels without changing the rest face.

blender -b --python-exit-code 1 --python build_connected_face_base.py -- SOURCE.blend TARGET.blend
"""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import bmesh


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
names = (
    "WB_FS_v1.0_continuous_mobile_probe",
    "WB_FS_continuous_face_panel",
    "WB_FS_mouth_surface_panel_candidate",
)
objects = [bpy.data.objects[name] for name in names]
assert all(obj.type == "MESH" and obj.parent == objects[0].parent for obj in objects)
assert all([key.name for key in obj.data.shape_keys.key_blocks] ==
           ["Basis", "Breathe"] for obj in objects)
assert all(len(obj.data.materials) == 1 for obj in objects)
assert all(len(obj.data.uv_layers) == 1 for obj in objects)
assert len(objects[0].parent.data.bones) == 31

# Join keeps the active object's UV layer. All three materials sample their own
# per-face UV coordinates through that same layer after the names are aligned.
for obj in objects:
    obj.data.uv_layers[0].name = "UVMap"
bpy.ops.object.select_all(action="DESELECT")
for obj in objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = objects[0]
bpy.ops.object.join()
joined = objects[0]
mesh = joined.data
assert [material.name for material in mesh.materials] == [
    "WB mobile nearest-surface material",
    "WB Forest Spirit face material",
    "WB mouth panel neutral candidate",
]
assert len(mesh.vertices) == 7395
assert sum(len(face.vertices) - 2 for face in mesh.polygons) == 14958

# A coincident position is safe to weld only if its shape-key point and full
# skin-weight vector agree. Otherwise the neutral still can match while the
# animated seam opens.
groups = defaultdict(list)
for vertex in mesh.vertices:
    groups[tuple(round(value, 7) for value in vertex.co)].append(vertex.index)
duplicates = [indices for indices in groups.values() if len(indices) > 1]
assert len(duplicates) == 68 and sum(map(len, duplicates)) == 140
breathe = mesh.shape_keys.key_blocks["Breathe"]


def weights(index):
    return {joined.vertex_groups[item.group].name: item.weight
            for item in mesh.vertices[index].groups}


max_key_delta = 0.0
max_weight_delta = 0.0
for indices in duplicates:
    original = indices[0]
    original_weights = weights(original)
    for index in indices[1:]:
        max_key_delta = max(max_key_delta,
                            math.dist(breathe.data[original].co,
                                      breathe.data[index].co))
        other_weights = weights(index)
        differences = [abs(original_weights.get(name, 0) - other_weights.get(name, 0))
                       for name in original_weights.keys() | other_weights.keys()]
        if differences:
            max_weight_delta = max(max_weight_delta, max(differences))
assert max_key_delta < 1e-7 and max_weight_delta < 1e-7

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-6)
bpy.ops.object.mode_set(mode="OBJECT")
mesh = joined.data
topology = bmesh.new()
topology.from_mesh(mesh)
boundary_edges = sum(edge.is_boundary for edge in topology.edges)
nonmanifold_edges = sum(not edge.is_manifold for edge in topology.edges)
topology.free()
report = {
    "source": str(source),
    "target": str(target),
    "joined_vertices": 7395,
    "welded_vertices": len(mesh.vertices),
    "merged_vertices": 7395 - len(mesh.vertices),
    "triangles": sum(len(face.vertices) - 2 for face in mesh.polygons),
    "bones": len(joined.parent.data.bones),
    "materials": [material.name for material in mesh.materials],
    "shape_keys": [key.name for key in mesh.shape_keys.key_blocks],
    "max_duplicate_breathe_delta_m": max_key_delta,
    "max_duplicate_weight_delta": max_weight_delta,
    "boundary_edges": boundary_edges,
    "nonmanifold_edges": nonmanifold_edges,
    "status": "connected_neutral_candidate",
}
assert report["welded_vertices"] == 7323
assert report["merged_vertices"] == 72
assert report["triangles"] == 14958
assert boundary_edges == nonmanifold_edges == 0
target.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("CONNECTED_FACE_BASE " + json.dumps(report))
