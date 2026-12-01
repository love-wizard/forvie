"""Cut a small mouth aperture into the current mobile Forest Spirit head.

The generated Blend is a visual probe. It must retain the approved neutral
face and show a real opening at full MouthOpen before export is considered.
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
original_triangles = len(mesh.polygons)

mouth_material = bpy.data.materials.new("WB mouth cavity probe")
mouth_material.diffuse_color = (0.055, 0.023, 0.020, 1)
mouth_material.use_nodes = True
mouth_material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
    0.055, 0.023, 0.020, 1
)
mouth_material.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = 0.9
mouth_material_index = len(mesh.materials)
mesh.materials.append(mouth_material)
debug_lip_material_index = None
if "--debug-lip-material" in sys.argv:
    debug_lip = bpy.data.materials.new("WB debug lip topology")
    debug_lip.diffuse_color = (0.85, 0.02, 0.02, 1)
    debug_lip.use_nodes = True
    debug_lip.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = debug_lip.diffuse_color
    debug_lip_material_index = len(mesh.materials)
    mesh.materials.append(debug_lip)

bm = bmesh.new()
bm.from_mesh(mesh)
uv_layer = bm.loops.layers.uv.active
deform = bm.verts.layers.deform.verify()
assert uv_layer is not None
source_bm = bm.copy()
bmesh.ops.triangulate(source_bm, faces=list(source_bm.faces))
source_bm.faces.ensure_lookup_table()
source_uv = source_bm.loops.layers.uv.active
source_surface = BVHTree.FromBMesh(source_bm)


def projected_uv(position, front_ray=False):
    if front_ray:
        hit, _, face_index, _ = source_surface.ray_cast(
            Vector((0.6, position.y, position.z)), Vector((-1, 0, 0))
        )
    else:
        hit, _, face_index, _ = source_surface.find_nearest(position)
    assert hit is not None
    face = source_bm.faces[face_index]
    assert len(face.verts) == 3
    a, b, c = [vertex.co for vertex in face.verts]
    first, second, offset = b - a, c - a, hit - a
    aa, ab, bb = first.dot(first), first.dot(second), second.dot(second)
    ac, bc = offset.dot(first), offset.dot(second)
    denominator = aa * bb - ab * ab
    beta = (bb * ac - ab * bc) / denominator
    gamma = (aa * bc - ab * ac) / denominator
    return sum((loop[source_uv].uv * weight for loop, weight in zip(
        face.loops, (1 - beta - gamma, beta, gamma))), Vector((0, 0)))


def face_at(y, z):
    point, _, _, _ = source_surface.ray_cast(Vector((0.6, y, z)), Vector((-1, 0, 0)))
    assert point is not None, (y, z)
    return point


def ordered_boundary(edges):
    neighbors = {}
    for edge in edges:
        a, b = edge.verts
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
    assert all(len(items) == 2 for items in neighbors.values())
    first = next(iter(neighbors))
    ordered = [first]
    previous = None
    while True:
        current = ordered[-1]
        next_vertex = next(item for item in neighbors[current] if item is not previous)
        if next_vertex is first:
            break
        ordered.append(next_vertex)
        previous = current
    assert len(ordered) == len(edges)
    return ordered


center_y = float(sys.argv[sys.argv.index("--center-y") + 1]) if "--center-y" in sys.argv else -0.040
center_z = float(sys.argv[sys.argv.index("--center-z") + 1]) if "--center-z" in sys.argv else 0.078
front_min_x = float(sys.argv[sys.argv.index("--front-min-x") + 1]) if "--front-min-x" in sys.argv else 0.30
opening_width = float(sys.argv[sys.argv.index("--opening-width") + 1]) if "--opening-width" in sys.argv else 0.028
opening_height = float(sys.argv[sys.argv.index("--opening-height") + 1]) if "--opening-height" in sys.argv else 0.009
safe_skin_uv = (Vector((0.089, 0.468)) if "--lip-cream-uv" in sys.argv
                else projected_uv(face_at(center_y, center_z + 0.03)))
edges = [edge for edge in bm.edges if (
    lambda p: p.x > front_min_x and abs(p.y - center_y) < 0.060 and center_z - 0.023 < p.z < center_z + 0.032
)((edge.verts[0].co + edge.verts[1].co) * 0.5)]
bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
cut_faces = []
for face in bm.faces:
    point = face.calc_center_median()
    if (((point.y - center_y) / opening_width) ** 2
            + ((point.z - center_z) / opening_height) ** 2 < 1):
        visible = face_at(point.y, point.z)
        if point.x > front_min_x and abs(point.x - visible.x) < 0.008:
            cut_faces.append(face)
assert len(cut_faces) >= 8
bmesh.ops.delete(bm, geom=cut_faces, context="FACES")
boundary_edges = [edge for edge in bm.edges if len(edge.link_faces) == 1]
outer = ordered_boundary(boundary_edges)
assert 8 <= len(outer) <= 50
lip_outer = outer
ring_opening = []
if "--smooth-lip-ring" in sys.argv:
    lip_outer = []
    for vertex in outer:
        angle = math.atan2((vertex.co.z - center_z) / opening_height,
                           (vertex.co.y - center_y) / opening_width)
        y = center_y + 0.61 * opening_width * math.cos(angle)
        z = center_z + 0.60 * opening_height * math.sin(angle)
        surface = face_at(y, z)
        ring_vertex = bm.verts.new(Vector((surface.x + 0.001, y, z)))
        for group, weight in vertex[deform].items():
            ring_vertex[deform][group] = weight
        lip_outer.append(ring_vertex)
        ring_opening.append((ring_vertex, 1 if z >= center_z else -1))
    for index in range(len(outer)):
        following = (index + 1) % len(outer)
        face = bm.faces.new((outer[index], outer[following],
                             lip_outer[following], lip_outer[index]))
        for loop in face.loops:
            loop[uv_layer].uv = (projected_uv(loop.vert.co, True)
                                 if "--surface-lip-uv" in sys.argv else safe_skin_uv)
inner = []
inner_uv = {}
opening = []
for vertex in lip_outer:
    y = center_y + (vertex.co.y - center_y) * 0.70
    sign = 1 if vertex.co.z >= center_z else -1
    surface = face_at(y, center_z + sign * 0.001)
    if "--overlap-lips" in sys.argv:
        lip = bm.verts.new(Vector((surface.x - 0.002, y, center_z - sign * 0.002)))
    else:
        lip = bm.verts.new(Vector((surface.x + 0.001, y, center_z + sign * 0.0005)))
    for group, weight in vertex[deform].items():
        lip[deform][group] = weight
    inner.append(lip)
    inner_uv[lip] = safe_skin_uv
    opening.append((lip, sign, surface.x))

for index in range(len(lip_outer)):
    following = (index + 1) % len(lip_outer)
    face = bm.faces.new((lip_outer[index], lip_outer[following], inner[following], inner[index]))
    if debug_lip_material_index is not None:
        face.material_index = debug_lip_material_index
    for loop in face.loops:
        loop[uv_layer].uv = (projected_uv(loop.vert.co, "--ray-lip-uv" in sys.argv)
                             if "--project-lip-uv" in sys.argv else safe_skin_uv)

cavity_center_x = sum(surface_x for _, _, surface_x in opening) / len(opening) - 0.003
cavity_center = bm.verts.new(Vector((cavity_center_x, center_y, center_z)))
cavity_center[deform][body.vertex_groups["head"].index] = 1
for index in range(len(inner)):
    following = (index + 1) % len(inner)
    face = bm.faces.new((inner[index], inner[following], cavity_center))
    face.material_index = mouth_material_index
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
assert sum(len(edge.link_faces) != 2 for edge in bm.edges) == 0
bm.verts.index_update()
opening_indices = [(vertex.index, sign, surface_x) for vertex, sign, surface_x in opening]
ring_indices = [(vertex.index, sign) for vertex, sign in ring_opening]
bm.to_mesh(mesh)
bm.free()
source_bm.free()
mesh.update()

mouth_open = body.shape_key_add(name="MouthOpen", from_mix=False)
for index, sign, surface_x in opening_indices:
    point = mouth_open.data[index].co
    point.z = center_z + sign * 0.012
    point.x = surface_x + 0.003
for index, sign in ring_indices:
    point = mouth_open.data[index].co
    point.z += sign * 0.006
    point.x += 0.002

report = {
    "source": str(source), "source_triangles": original_triangles,
    "center_y": center_y,
    "center_z": center_z,
    "front_min_x": front_min_x,
    "opening_width": opening_width,
    "opening_height": opening_height,
    "lip_uv_mode": ("front_ray" if "--ray-lip-uv" in sys.argv
                     else "surface_projection") if "--project-lip-uv" in sys.argv else (
                         "cream_sample" if "--lip-cream-uv" in sys.argv else "single_sample"),
    "neutral_lip_overlap": "--overlap-lips" in sys.argv,
    "surface_lip_uv": "--surface-lip-uv" in sys.argv,
    "smooth_lip_ring_vertices": len(ring_indices),
    "triangles": sum(len(face.vertices) - 2 for face in mesh.polygons),
    "subdivided_edges": len(edges), "removed_faces": len(cut_faces),
    "mouth_boundary_vertices": len(outer),
    "shape_keys": [key.name for key in mesh.shape_keys.key_blocks],
    "bones": len(body.parent.data.bones),
    "status": "visual_candidate_only"
}
assert report["bones"] == 31
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("MOUTH_OPEN_PROBE " + json.dumps(report))
