"""Offline, boundary-preserving hind surface study on the exact v13 mesh.

Usage: blender -b --python-exit-code 1 --python this_file -- source.blend
       visible-outer-leg-r6.json output.blend
"""

import bpy
import bmesh
import json
import sys
from collections import defaultdict
from pathlib import Path

from mathutils import Vector


source, manifest, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
mesh = body.data
selection = json.loads(manifest.read_text())
assert len(mesh.polygons) == 14722 and len(selection["face_ids"]) == 269

# The source has a Data Transfer normal modifier. It must not overwrite normals
# on appended faces after the mesh is saved and rendered again.
old_vertex_count = len(mesh.vertices)
original_normals = body.vertex_groups.new(name="Diagnostic original normals only")
original_normals.add(list(range(old_vertex_count)), 1.0, "REPLACE")
for modifier in body.modifiers:
    if modifier.type == "DATA_TRANSFER":
        modifier.vertex_group = original_normals.name

material = bpy.data.materials.new("Hind cross section diagnostic cream")
material.diffuse_color = (0.73, 0.69, 0.55, 1)
material.use_nodes = True
shader = material.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value = material.diffuse_color
shader.inputs["Roughness"].default_value = 0.9
mesh.materials.append(material)
material_index = len(mesh.materials) - 1

bm = bmesh.new()
bm.from_mesh(mesh)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()
selected = {bm.faces[index] for index in selection["face_ids"]}
boundary = [edge for edge in bm.edges if len(edge.link_faces) == 2 and
            sum(face in selected for face in edge.link_faces) == 1]
assert len(boundary) == 67
neighbors = defaultdict(list)
for edge in boundary:
    a, b = edge.verts
    neighbors[a.index].append(b.index)
    neighbors[b.index].append(a.index)
assert all(len(indices) == 2 for indices in neighbors.values())
start = min(neighbors, key=lambda index: bm.verts[index].co.z)
loop = [start]
previous = None
current = start
while True:
    following = next(index for index in neighbors[current] if index != previous)
    if following == start:
        break
    loop.append(following)
    previous, current = current, following
assert len(loop) == 67 and loop[27] == 4022 and loop[55] == 4198

front = [bm.verts[index] for index in loop[:28]]
back = [bm.verts[index] for index in [loop[0]] + list(reversed(loop[55:]))]
top = [bm.verts[index] for index in loop[27:56]]
old_boundary_count = sum(edge.is_boundary for edge in bm.edges)
bmesh.ops.delete(bm, geom=list(selected), context="FACES_ONLY")
for edge in list(bm.edges):
    if not edge.link_faces:
        bm.edges.remove(edge)

shape_layer = bm.verts.layers.shape["Breathe"]
deform_layer = bm.verts.layers.deform.verify()
uv_layer = bm.loops.layers.uv.active
groups = {name: body.vertex_groups[name].index for name in
          ("hind_r_upper", "hind_r_lower", "hind_r_paw", "pelvis")}


def joint_weights(z):
    if z <= -0.44:
        return {"hind_r_paw": 0.8, "hind_r_lower": 0.2}
    if z <= -0.4:
        t = (z + 0.44) / 0.04
        return {"hind_r_paw": 0.8 - 0.6 * t,
                "hind_r_lower": 0.2 + 0.6 * t}
    if z <= -0.3:
        return {"hind_r_lower": 0.8, "hind_r_upper": 0.2}
    if z <= -0.22:
        t = (z + 0.3) / 0.08
        return {"hind_r_lower": 0.8 - 0.4 * t,
                "hind_r_upper": 0.2 + 0.4 * t}
    if z <= -0.17:
        t = (z + 0.22) / 0.05
        return {"hind_r_lower": 0.4 - 0.3 * t,
                "hind_r_upper": 0.6 + 0.3 * t}
    if z <= -0.12:
        return {"hind_r_lower": 0.1, "hind_r_upper": 0.9}
    return {"hind_r_upper": 0.75, "pelvis": 0.25}


# Two longitudinal rails form actual cross-sections at foot, hock, knee and
# haunch instead of the previous single center ridge. The table is deliberately
# character-specific; only the meshing/checking procedure is reusable.
sections = [
    (-0.497, -0.040, -0.050, -0.070),
    (-0.460, -0.050, -0.070, -0.102),
    (-0.420, -0.065, -0.077, -0.110),
    (-0.380, -0.065, -0.080, -0.118),
    (-0.340, -0.060, -0.070, -0.121),
    (-0.300, -0.030, -0.045, -0.123),
    (-0.260,  0.010, -0.010, -0.126),
    (-0.220,  0.020, -0.005, -0.124),
    (-0.180,  0.025, -0.005, -0.117),
    (-0.140,  0.015, -0.045, -0.109),
    (-0.105,  0.020, -0.030, -0.092),
]


def new_rail_vertex(co):
    vertex = bm.verts.new(Vector(co))
    vertex[shape_layer] = vertex.co.copy()
    for name, weight in joint_weights(co[2]).items():
        vertex[deform_layer][groups[name]] = weight
    return vertex


rail_front = [new_rail_vertex((x_front, y, z))
              for z, x_front, _x_back, y in sections]
rail_back = [new_rail_vertex((x_back, y + 0.006, z))
             for z, _x_front, x_back, y in sections]


def advance_strip(chain, rail):
    def progress(vertices):
        lengths = [0.0]
        for a, b in zip(vertices, vertices[1:]):
            lengths.append(lengths[-1] + (a.co - b.co).length)
        return [distance / lengths[-1] for distance in lengths]

    edge_progress = progress(chain)
    rail_progress = progress(rail)
    i = j = 0
    faces = []
    while i < len(chain) - 1 or j < len(rail) - 1:
        if j == len(rail) - 1 or (i < len(chain) - 1 and
                                  edge_progress[i + 1] <= rail_progress[j + 1]):
            faces.append(bm.faces.new((chain[i], chain[i + 1], rail[j])))
            i += 1
        else:
            faces.append(bm.faces.new((chain[i], rail[j + 1], rail[j])))
            j += 1
    return faces


faces = advance_strip(front, rail_front) + advance_strip(back, rail_back)
for i in range(len(sections) - 1):
    faces.append(bm.faces.new((rail_front[i], rail_back[i],
                               rail_back[i + 1], rail_front[i + 1])))
faces.append(bm.faces.new((front[0], rail_back[0], rail_front[0])))

# The non-planar haunch boundary is kept in place. A small upper center fills
# its irregular outline; visual review must still reject exposed inner layers.
cap_center = new_rail_vertex((-0.023, -0.074, -0.103))
cap = top + [rail_back[-1], rail_front[-1]]
for a, b in zip(cap, cap[1:] + cap[:1]):
    faces.append(bm.faces.new((a, b, cap_center)))

new_faces = [face for face in bm.faces if face in faces]
for face in new_faces:
    face.material_index = material_index
    for face_loop in face.loops:
        face_loop[uv_layer].uv = (0.5, 0.5)
bmesh.ops.recalc_face_normals(bm, faces=new_faces)
report = {
    "source": str(source),
    "cut_faces": len(selected),
    "cut_boundary": len(boundary),
    "old_boundary": old_boundary_count,
    "new_boundary": sum(edge.is_boundary for edge in bm.edges),
    "new_nonmanifold": sum(not edge.is_manifold for edge in bm.edges),
    "old_triangles": len(mesh.polygons),
    "new_triangles": sum(len(face.verts) - 2 for face in bm.faces),
    "cross_sections": len(sections),
    "new_faces": len(new_faces),
    "material": "diagnostic_flat_cream",
    "status": "offline_visual_probe",
}
assert report["old_boundary"] == report["new_boundary"] == 60, report
bm.to_mesh(mesh)
bm.free()
mesh.update()
bpy.context.preferences.filepaths.save_version = 0
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("HIND_CROSS_SECTION " + json.dumps(report))
