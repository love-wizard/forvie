"""Replace the near-ear inner UV island without retaining deleted-face wires.

Run: blender -b --python build_ear_surface_v22.py -- SOURCE.blend TARGET.blend
This is a visual candidate. The surrounding generated ear layers still need
full topology and target-device acceptance before production use.
"""

import json
import sys
from pathlib import Path

import bmesh
import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
face = bpy.data.objects["WB_FS_continuous_face_panel"]
armature = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
assert len(body.data.polygons) == 14581
assert len(face.data.polygons) == 236
assert len(armature.data.bones) == 31
assert list(body.data.shape_keys.key_blocks.keys()) == ["Basis", "Breathe"]

for obj in bpy.context.selected_objects:
    obj.select_set(False)
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="DESELECT")
mesh = bmesh.from_edit_mesh(body.data)
uv = mesh.loops.layers.uv.active
assert uv is not None
original_boundary_count = sum(edge.is_boundary for edge in mesh.edges)
original_nonmanifold_count = sum(not edge.is_manifold for edge in mesh.edges)
original_wire_edges = {edge for edge in mesh.edges if len(edge.link_faces) == 0}

def inside(face):
    x, y, z = face.calc_center_median()
    u = sum(loop[uv].uv.x for loop in face.loops) / len(face.loops)
    v = sum(loop[uv].uv.y for loop in face.loops) / len(face.loops)
    return (.11 < x < .25 and -.21 < y < -.075 and .275 < z < .43
            and .54 < u < .61 and .65 < v < .74)


removed = [polygon for polygon in mesh.faces if inside(polygon)]
assert len(removed) == 29, len(removed)
removed_set = set(removed)
boundary = {
    edge for polygon in removed for edge in polygon.edges
    if any(other not in removed_set for other in edge.link_faces)
}
original_uv = {
    loop.vert.index: tuple(loop[uv].uv)
    for polygon in removed for loop in polygon.loops
}
bmesh.ops.delete(mesh, geom=removed, context="FACES_ONLY")
open_edges = [edge for edge in boundary if edge.is_valid and len(edge.link_faces) == 1]
assert len(open_edges) == 17, len(open_edges)
filled = bmesh.ops.holes_fill(mesh, edges=open_edges)["faces"]
assert len(filled) == 1 and len(filled[0].verts) == 17
replacement = bmesh.ops.triangulate(
    mesh, faces=filled, quad_method="BEAUTY", ngon_method="BEAUTY"
)["faces"]
assert len(replacement) == 15, len(replacement)
for polygon in replacement:
    for loop in polygon.loops:
        loop[uv].uv = original_uv.get(loop.vert.index, (.58, .69))
new_wire_edges = [
    edge for edge in mesh.edges
    if len(edge.link_faces) == 0 and edge not in original_wire_edges
]
assert len(new_wire_edges) == 31, len(new_wire_edges)
for edge in new_wire_edges:
    mesh.edges.remove(edge)
new_boundary_count = sum(edge.is_boundary for edge in mesh.edges)
new_nonmanifold_count = sum(not edge.is_manifold for edge in mesh.edges)
bmesh.update_edit_mesh(body.data)
bpy.ops.object.mode_set(mode="OBJECT")

assert len(body.data.vertices) == 7234
assert len(body.data.polygons) == 14567
assert len(face.data.polygons) == 236
assert list(body.data.shape_keys.key_blocks.keys()) == ["Basis", "Breathe"]
assert new_boundary_count == original_boundary_count
assert new_nonmanifold_count == original_nonmanifold_count
target.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
report = {
    "source": str(source), "target": str(target),
    "removed_body_faces": len(removed),
    "boundary_edges": len(open_edges),
    "replacement_triangles": len(replacement),
    "removed_orphan_edges": len(new_wire_edges),
    "body_triangles": len(body.data.polygons),
    "face_triangles": len(face.data.polygons),
    "bones": len(armature.data.bones),
    "shape_keys": list(body.data.shape_keys.key_blocks.keys()),
    "boundary_edges_before": original_boundary_count,
    "boundary_edges_after": new_boundary_count,
    "nonmanifold_edges_before": original_nonmanifold_count,
    "nonmanifold_edges_after": new_nonmanifold_count,
    "status": "debug_visual_review_required",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("GREET_EAR_SURFACE", json.dumps(report))
