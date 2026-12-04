"""Replace the crossing right-chest feather faces on the split-face mother.

Run with Blender: blender -b --python build_chest_surface_v17.py -- SOURCE.blend TARGET.blend
This deliberately makes a broad connected surface. It is a Debug review
candidate; the flatter neutral feather detail still requires art acceptance.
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
assert len(body.data.polygons) + len(face.data.polygons) == 14958
assert len(armature.data.bones) == 31
assert list(body.data.shape_keys.key_blocks.keys()) == ["Basis", "Breathe"]

# Local coordinates of the first-pet body mesh. Select by rest-space position
# instead of mutable face indices so the operation is reproducible from v8.
selected = {
    polygon.index
    for polygon in body.data.polygons
    if polygon.center.x > .28
    and -.01 < polygon.center.y < .06
    and -.11 < polygon.center.z < .01
}
assert len(selected) == 159, len(selected)
original_vertex_count = len(body.data.vertices)
for obj in bpy.context.selected_objects:
    obj.select_set(False)
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="DESELECT")
mesh = bmesh.from_edit_mesh(body.data)
mesh.faces.ensure_lookup_table()
removed = [mesh.faces[index] for index in selected]
removed_set = set(removed)
boundary = {
    edge
    for polygon in removed
    for edge in polygon.edges
    if any(neighbor not in removed_set for neighbor in edge.link_faces)
}
bmesh.ops.delete(mesh, geom=removed, context="FACES_ONLY")
open_edges = [edge for edge in boundary if edge.is_valid and len(edge.link_faces) == 1]
assert len(open_edges) == 55, len(open_edges)
filled = bmesh.ops.holes_fill(mesh, edges=open_edges)["faces"]
assert sorted(len(polygon.verts) for polygon in filled) == [4, 18]
triangles = bmesh.ops.triangulate(
    mesh, faces=filled, quad_method="BEAUTY", ngon_method="BEAUTY"
)["faces"]
assert len(triangles) == 18, len(triangles)
uv = mesh.loops.layers.uv.active
assert uv is not None
for polygon in triangles:
    for loop in polygon.loops:
        loop[uv].uv = (.8052, .5058)
bmesh.update_edit_mesh(body.data)
bpy.ops.object.mode_set(mode="OBJECT")

assert len(body.data.vertices) == original_vertex_count == 7234
assert len(body.data.polygons) == 14581
assert len(face.data.polygons) == 236
assert list(body.data.shape_keys.key_blocks.keys()) == ["Basis", "Breathe"]
assert len(armature.data.bones) == 31
target.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
report = {
    "source": str(source),
    "target": str(target),
    "removed_body_faces": len(selected),
    "boundary_edges": len(open_edges),
    "replacement_triangles": len(triangles),
    "body_triangles": len(body.data.polygons),
    "face_triangles": len(face.data.polygons),
    "bones": len(armature.data.bones),
    "shape_keys": list(body.data.shape_keys.key_blocks.keys()),
    "status": "debug_visual_review_required",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("GREET_CHEST_SURFACE", json.dumps(report))
