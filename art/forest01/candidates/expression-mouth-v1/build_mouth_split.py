"""Probe a real upper/lower lip split on the visible mobile body shell."""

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
original_body_triangles = sum(len(face.vertices) - 2 for face in mesh.polygons)
face_panel = bpy.data.objects.get("WB_FS_continuous_face_panel")
other_triangles = (sum(len(face.vertices) - 2 for face in face_panel.data.polygons)
                   if face_panel is not None else 0)
assert [key.name for key in mesh.shape_keys.key_blocks] == ["Basis", "Breathe"]
source_bm = bmesh.new()
source_bm.from_mesh(mesh)
source_boundary_edges = sum(len(edge.link_faces) != 2 for edge in source_bm.edges)
source_boundary_length = sum(edge.calc_length() for edge in source_bm.edges
                             if len(edge.link_faces) != 2)
surface = BVHTree.FromBMesh(source_bm)


def visible_x(y, z):
    point, _, _, _ = surface.ray_cast(Vector((.7, y, z)), Vector((-1, 0, 0)))
    return point.x if point else None


bm = bmesh.new()
bm.from_mesh(mesh)
deform = bm.verts.layers.deform.verify()
seam_z = .0935
center_y = -.080
half_width = .028
region = [face for face in bm.faces if any(
    .325 < vertex.co.x < .43 and -.115 < vertex.co.y < -.045
    and .075 < vertex.co.z < .115 for vertex in face.verts
)]
geometry = list(set(region) | {edge for face in region for edge in face.edges}
                | {vertex for face in region for vertex in face.verts})
bmesh.ops.bisect_plane(bm, geom=geometry, dist=1e-6,
                       plane_co=(0, 0, seam_z), plane_no=(0, 0, 1),
                       clear_inner=False, clear_outer=False)
seam_edges = []
for edge in bm.edges:
    if len(edge.link_faces) != 2:
        continue
    a, b = edge.verts
    midpoint = (a.co + b.co) * .5
    if (abs(a.co.z - seam_z) > 1e-5 or abs(b.co.z - seam_z) > 1e-5
            or abs(midpoint.y - center_y) > half_width
            or midpoint.x < .30):
        continue
    front = visible_x(midpoint.y, seam_z)
    if front is None or abs(midpoint.x - front) > .008:
        continue
    face_heights = [face.calc_center_median().z for face in edge.link_faces]
    if min(face_heights) < seam_z < max(face_heights):
        seam_edges.append(edge)
assert len(seam_edges) >= 3, len(seam_edges)

bmesh.ops.split_edges(bm, edges=seam_edges)
upper_edges = {}
lower_edges = {}
for edge in bm.edges:
    if len(edge.link_faces) != 1:
        continue
    a, b = edge.verts
    midpoint = (a.co + b.co) * .5
    if (abs(a.co.z - seam_z) > 1e-5 or abs(b.co.z - seam_z) > 1e-5
            or abs(midpoint.y - center_y) > half_width + .005
            or midpoint.x < .30):
        continue
    front = visible_x(midpoint.y, seam_z)
    if front is None or abs(midpoint.x - front) > .008:
        continue
    key = tuple(sorted(tuple(round(float(v.co[i]), 6) for i in range(3))
                       for v in edge.verts))
    destination = (upper_edges if edge.link_faces[0].calc_center_median().z > seam_z
                   else lower_edges)
    destination[key] = edge
matched_keys = sorted(set(upper_edges) & set(lower_edges),
                      key=lambda pair: (pair[0][1] + pair[1][1]) * .5)
assert len(matched_keys) == len(seam_edges), (len(matched_keys), len(seam_edges))

cavity = bpy.data.materials.new("WB inset mouth cavity candidate")
cavity.diffuse_color = (.015, .004, .006, 1)
cavity.use_nodes = True
cavity.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
    .015, .004, .006, 1
)
cavity_index = len(mesh.materials)
mesh.materials.append(cavity)
lower_vertices = set()
inner_vertices = set()
inner_by_position = {}
for key in matched_keys:
    upper = upper_edges[key]
    lower = lower_edges[key]
    upper_by_position = {tuple(round(float(v.co[i]), 6) for i in range(3)): v
                         for v in upper.verts}
    lower_by_position = {tuple(round(float(v.co[i]), 6) for i in range(3)): v
                         for v in lower.verts}
    ordered = sorted(upper_by_position, key=lambda position: position[1])
    upper_a, upper_b = (upper_by_position[position] for position in ordered)
    lower_a, lower_b = (lower_by_position[position] for position in ordered)
    inner_pair = []
    for original in (upper_a, upper_b):
        position = tuple(round(float(original.co[i]), 6) for i in range(3))
        inner = inner_by_position.get(position)
        if inner is None:
            inner = bm.verts.new(original.co + Vector((-.013, 0, 0)))
            for group, weight in original[deform].items():
                inner[deform][group] = weight
            inner_by_position[position] = inner
        inner_pair.append(inner)
    inner_a, inner_b = inner_pair
    for quad in ((inner_a, inner_b, upper_b, upper_a),
                 (lower_a, lower_b, inner_b, inner_a)):
        face = bm.faces.new(quad)
        face.material_index = cavity_index
    inner_vertices.update((inner_a, inner_b))
    lower_vertices.update((lower_a, lower_b))

bm.verts.index_update()
lower_indices = {vertex.index for vertex in lower_vertices}
inner_indices = {vertex.index for vertex in inner_vertices}
boundary_edges = sum(len(edge.link_faces) != 2 for edge in bm.edges)
boundary_length = sum(edge.calc_length() for edge in bm.edges
                      if len(edge.link_faces) != 2)
bm.to_mesh(mesh)
bm.free()
source_bm.free()
mesh.update()

mouth_open = body.shape_key_add(name="MouthOpen", from_mix=False)
mouth_open.value = 0.0
max_lower_shift = 0.0
for vertex in mesh.vertices:
    point = vertex.co
    lateral = max(0.0, 1.0 - ((point.y - center_y) / half_width) ** 2)
    forward = max(0.0, min(1.0, (point.x - .26) / .07))
    if vertex.index in lower_indices:
        falloff = 1.0
    elif vertex.index in inner_indices:
        falloff = .5
    elif point.z < seam_z:
        falloff = max(0.0, min(1.0, (point.z - .025) / (seam_z - .025)))
    else:
        falloff = 0.0
    shift = .018 * lateral * forward * falloff
    if shift > 0:
        mouth_open.data[vertex.index].co.z -= shift
        if vertex.index in inner_indices:
            mouth_open.data[vertex.index].co.x -= .004 * lateral
        elif vertex.index in lower_indices:
            mouth_open.data[vertex.index].co.x -= .006 * lateral
    if vertex.index in lower_indices:
        max_lower_shift = max(max_lower_shift, shift)

report = {
    "source": str(source), "original_triangles": original_body_triangles + other_triangles,
    "triangles": sum(len(face.vertices) - 2 for face in mesh.polygons) + other_triangles,
    "body_triangles": sum(len(face.vertices) - 2 for face in mesh.polygons),
    "other_triangles": other_triangles,
    "split_edges": len(seam_edges), "matched_edges": len(matched_keys),
    "max_lower_shift_m": round(max_lower_shift, 6),
    "boundary_edges": boundary_edges, "source_boundary_edges": source_boundary_edges,
    "boundary_length_m": round(boundary_length, 6),
    "source_boundary_length_m": round(source_boundary_length, 6),
    "shape_keys": [key.name for key in mesh.shape_keys.key_blocks],
    "default_mouth_open_weight": mouth_open.value,
    "bones": len(body.parent.data.bones), "status": "visual_candidate_only",
}
assert report["bones"] == 31
print("MOUTH_SPLIT_AUDIT " + json.dumps(report))
assert report["triangles"] <= 15000
assert abs(boundary_length - source_boundary_length) < 1e-5
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("MOUTH_SPLIT_CANDIDATE " + json.dumps(report))
