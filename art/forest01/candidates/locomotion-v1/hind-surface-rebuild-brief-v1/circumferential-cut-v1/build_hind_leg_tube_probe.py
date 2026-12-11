"""Offline connected full-volume hind-leg replacement on the v13 mother.

The selected original leg has one 24-edge hip boundary and a closed paw end.
Keep the exact hip boundary, build ring sections through knee/hock/paw, and
blend new skin weights from the old seam. Diagnostic flat materials only.

Usage: blender -b --python-exit-code 1 --python this_file --
       SOURCE.blend core-selection.json OUTPUT.blend
"""

import bpy
import bmesh
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from mathutils import Vector


source, manifest, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
mesh = body.data
selection = json.loads(manifest.read_text())
assert selection["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest(), (
    "The face-ID selection belongs to a different source mesh"
)
assert len(mesh.polygons) == 14722 and selection["face_count"] == 296
assert selection["boundary_edges"] == 24

# Protect new normals from the existing body's Data Transfer normal modifier.
original_normals = body.vertex_groups.new(name="Diagnostic original normals only")
original_normals.add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
for modifier in body.modifiers:
    if modifier.type == "DATA_TRANSFER":
        modifier.vertex_group = original_normals.name

for name, color in (("Hind tube diagnostic cream", (0.73, 0.69, 0.55, 1)),
                    ("Hind tube diagnostic moss paw", (0.27, 0.36, 0.16, 1))):
    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = 0.9
    mesh.materials.append(material)
cream_index, paw_index = len(mesh.materials) - 2, len(mesh.materials) - 1

bm = bmesh.new()
bm.from_mesh(mesh)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()
selected = {bm.faces[index] for index in selection["face_ids"]}
boundary = [edge for edge in bm.edges if len(edge.link_faces) == 2 and
            sum(face in selected for face in edge.link_faces) == 1]
assert len(boundary) == 24
neighbors = defaultdict(list)
for edge in boundary:
    a, b = edge.verts
    neighbors[a.index].append(b.index)
    neighbors[b.index].append(a.index)
assert all(len(indices) == 2 for indices in neighbors.values())
start = min(neighbors)
loop = [start]
previous = None
current = start
while True:
    following = next(index for index in neighbors[current] if index != previous)
    if following == start:
        break
    loop.append(following)
    previous, current = current, following
assert len(loop) == 24
hip = [bm.verts[index] for index in loop]
old_boundary = sum(edge.is_boundary for edge in bm.edges)

deform = bm.verts.layers.deform.verify()
shape = bm.verts.layers.shape["Breathe"]
uv = bm.loops.layers.uv.active
groups = {name: body.vertex_groups[name].index for name in
          ("hind_r_upper", "hind_r_lower", "hind_r_paw", "pelvis")}
seam_weights = [dict(vertex[deform]) for vertex in hip]

bmesh.ops.delete(bm, geom=list(selected), context="FACES_ONLY")
for edge in list(bm.edges):
    if not edge.link_faces:
        bm.edges.remove(edge)

# Values are source-mesh local coordinates, chosen from the selected leg's
# 5 cm height slices rather than the rig's displaced knee centers. The last
# two rings round the paw; the sole is closed with a fan below them.
sections = [
    (-0.240, -0.006, -0.050, 0.063, 0.053),
    (-0.280, -0.043, -0.054, 0.056, 0.046),
    (-0.320, -0.073, -0.057, 0.043, 0.039),
    (-0.360, -0.083, -0.061, 0.035, 0.034),
    (-0.400, -0.078, -0.068, 0.037, 0.036),
    (-0.440, -0.066, -0.073, 0.041, 0.038),
    (-0.475, -0.059, -0.073, 0.047, 0.040),
    (-0.493, -0.058, -0.073, 0.041, 0.034),
]


def authored_weights(z):
    if z >= -0.25:
        return {"hind_r_upper": 0.90, "pelvis": 0.10}
    if z >= -0.30:
        return {"hind_r_upper": 0.70, "hind_r_lower": 0.30}
    if z >= -0.35:
        return {"hind_r_upper": 0.45, "hind_r_lower": 0.55}
    if z >= -0.40:
        return {"hind_r_upper": 0.15, "hind_r_lower": 0.85}
    if z >= -0.45:
        return {"hind_r_lower": 0.65, "hind_r_paw": 0.35}
    return {"hind_r_lower": 0.08, "hind_r_paw": 0.92}


angles = []
for vertex in hip:
    angle = math.atan2(vertex.co.y + 0.04, vertex.co.x + 0.005)
    if angles:
        while angle < angles[-1] - math.pi:
            angle += 2 * math.pi
        # Two inherited top-ring points locally reverse by only a few degrees.
        # Preserve the loop order without wrapping a full second revolution.
        angle = max(angle, angles[-1] + 0.02)
    angles.append(angle)
assert 5.0 < angles[-1] - angles[0] < 6.2

rings = []
for ring_index, (z, cx, cy, rx, ry) in enumerate(sections):
    ring = []
    for index, angle in enumerate(angles):
        vertex = bm.verts.new(Vector((cx + rx * math.cos(angle),
                                      cy + ry * math.sin(angle), z)))
        vertex[shape] = vertex.co.copy()
        wanted = {groups[name]: weight for name, weight in authored_weights(z).items()}
        seam_mix = (0.65 if ring_index == 0 else 0.25 if ring_index == 1 else 0)
        combined = defaultdict(float)
        for group, weight in seam_weights[index].items():
            combined[group] += seam_mix * weight
        for group, weight in wanted.items():
            combined[group] += (1 - seam_mix) * weight
        total = sum(combined.values())
        for group, weight in combined.items():
            if weight > 1e-5:
                vertex[deform][group] = weight / total
        ring.append(vertex)
    rings.append(ring)

faces = []
for upper, lower in zip([hip] + rings[:-1], rings):
    for index in range(len(hip)):
        next_index = (index + 1) % len(hip)
        face = bm.faces.new((upper[index], upper[next_index],
                             lower[next_index], lower[index]))
        face.material_index = paw_index if lower[0].co.z <= -0.40 else cream_index
        faces.append(face)

sole_center = bm.verts.new(Vector((-0.058, -0.073, -0.500)))
sole_center[shape] = sole_center.co.copy()
sole_center[deform][groups["hind_r_paw"]] = 1.0
for index in range(len(hip)):
    face = bm.faces.new((rings[-1][index], rings[-1][(index + 1) % len(hip)],
                         sole_center))
    face.material_index = paw_index
    faces.append(face)
for face in faces:
    for face_loop in face.loops:
        face_loop[uv].uv = (0.5, 0.5)
bmesh.ops.recalc_face_normals(bm, faces=faces)

report = {
    "source": str(source),
    "selected_faces": len(selected),
    "hip_boundary_edges": len(boundary),
    "cross_sections": len(sections),
    "original_boundary_edges": old_boundary,
    "candidate_boundary_edges": sum(edge.is_boundary for edge in bm.edges),
    "candidate_nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
    "source_triangles": len(mesh.polygons),
    "candidate_triangles": sum(len(face.verts) - 2 for face in bm.faces),
    "status": "offline_visual_probe",
}
assert report["original_boundary_edges"] == report["candidate_boundary_edges"] == 60
assert report["candidate_nonmanifold_edges"] == 60
bm.to_mesh(mesh)
bm.free()
mesh.update()
target.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("HIND_CORE_TUBE " + json.dumps(report))
