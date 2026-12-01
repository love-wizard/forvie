"""Visual probe: a skinned, retractable mouth cavity on the unchanged face.

This is not a production mouth. It tests whether the existing generated facial
layers can support a small mouth shape without cutting the approved neutral.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
mesh = body.data
assert [key.name for key in mesh.shape_keys.key_blocks] == ["Basis", "Breathe"]

mouth = bpy.data.materials.new("WB mouth overlay probe")
mouth.diffuse_color = (0.045, 0.018, 0.016, 1)
mouth.use_nodes = True
mouth.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = mouth.diffuse_color
material_index = len(mesh.materials)
mesh.materials.append(mouth)

surface_bm = bmesh.new()
surface_bm.from_mesh(mesh)
surface = BVHTree.FromBMesh(surface_bm)


def surface_x(y, z):
    point, _, _, _ = surface.ray_cast(Vector((0.6, y, z)), Vector((-1, 0, 0)))
    assert point is not None
    return point.x


bm = bmesh.new()
bm.from_mesh(mesh)
deform = bm.verts.layers.deform.verify()
head_group = body.vertex_groups["head"].index
center_y, center_z = -0.066, 0.075
segments = 8
front, back, open_coords = [], [], []
for i in range(segments):
    angle = i * 2 * math.pi / segments
    y = center_y + 0.026 * math.cos(angle)
    z = center_z + 0.010 * math.sin(angle)
    x = surface_x(y, z)
    for ring, offset in ((front, 0.003), (back, 0.001)):
        vertex = bm.verts.new((x - 0.04, center_y, center_z))
        vertex[deform][head_group] = 1.0
        ring.append(vertex)
        open_coords.append((vertex, Vector((x + offset, y, z))))
center_x = surface_x(center_y, center_z)
front_center = bm.verts.new((center_x - 0.04, center_y, center_z))
back_center = bm.verts.new((center_x - 0.04, center_y, center_z))
for vertex, offset in ((front_center, 0.004), (back_center, 0)):
    vertex[deform][head_group] = 1.0
    open_coords.append((vertex, Vector((center_x + offset, center_y, center_z))))
for i in range(segments):
    following = (i + 1) % segments
    for vertices in (
        (front_center, front[i], front[following]),
        (back_center, back[following], back[i]),
        (front[i], back[i], back[following]),
        (front[i], back[following], front[following]),
    ):
        face = bm.faces.new(vertices)
        face.material_index = material_index
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
bm.verts.index_update()
indices = [(vertex.index, coord) for vertex, coord in open_coords]
bm.to_mesh(mesh)
bm.free()
surface_bm.free()
mesh.update()

mouth_open = body.shape_key_add(name="MouthOpen", from_mix=False)
for index, coord in indices:
    mouth_open.data[index].co = coord

report = {
    "source": str(source),
    "triangles": sum(len(face.vertices) - 2 for face in mesh.polygons),
    "bones": len(body.parent.data.bones),
    "shape_keys": [key.name for key in mesh.shape_keys.key_blocks],
    "mouth_is_separate_component": True,
    "status": "visual_probe_only",
}
assert report["triangles"] <= 15000
assert report["bones"] == 31
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("MOUTH_OVERLAY_PROBE " + json.dumps(report))
