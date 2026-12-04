"""Compare renderable mesh data across two Blender pet assets.

Run with Blender: blender -b --python script/audit-pet-surface-parity.py --
  SOURCE.blend TARGET.blend MESH_OBJECT [REPORT.json]

This ignores unused wire edges but includes face loops, UVs, shape keys,
vertex weights, and face material assignments. It does not replace a visual
review or a check of normals, lighting and runtime import.
"""

import hashlib
import json
import sys
from pathlib import Path

import bpy


args = sys.argv[sys.argv.index("--") + 1:]
assert len(args) in (3, 4), args
source, target, mesh_name = args[:3]


def signature(path):
    bpy.ops.wm.open_mainfile(filepath=str(Path(path).resolve()))
    obj = bpy.data.objects[mesh_name]
    mesh = obj.data
    uv_layer = mesh.uv_layers.active
    assert uv_layer is not None
    faces = []
    def canonical_corners(corners):
        # Ignore the starting loop but preserve winding; reversed triangles
        # change normals and must fail the comparison.
        return min(tuple(corners[index:] + corners[:index])
                   for index in range(len(corners)))

    for face in mesh.polygons:
        corners = []
        for index in face.loop_indices:
            loop = mesh.loops[index]
            corners.append((loop.vertex_index,
                            tuple(round(value, 7) for value in uv_layer.data[index].uv)))
        faces.append((face.material_index, face.use_smooth,
                      canonical_corners(corners)))
    keys = [
        (key.name, tuple(tuple(round(value, 7) for value in vertex.co)
                         for vertex in key.data))
        for key in mesh.shape_keys.key_blocks
    ] if mesh.shape_keys else []
    groups = [tuple(sorted((group.group, round(group.weight, 7))
                           for group in vertex.groups))
              for vertex in mesh.vertices]
    payload = (tuple(sorted(faces)), tuple(keys), tuple(groups),
               tuple(material.name if material else None for material in mesh.materials))
    return {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "faces": len(mesh.polygons),
        "surface_sha256": hashlib.sha256(repr(payload).encode()).hexdigest(),
    }


first = signature(source)
second = signature(target)
report = {"source": source, "target": target, "mesh": mesh_name,
          "source_summary": first, "target_summary": second,
          "surface_equal": first["surface_sha256"] == second["surface_sha256"]}
if len(args) == 4:
    Path(args[3]).write_text(json.dumps(report, indent=2) + "\n")
print("PET_SURFACE_PARITY", json.dumps(report))
assert report["surface_equal"], "Renderable mesh data differs"
