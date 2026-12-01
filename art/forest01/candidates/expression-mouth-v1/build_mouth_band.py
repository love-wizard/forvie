"""Test a connected, deformable mouth band on the visible body surface.

Usage: blender -b --python build_mouth_band.py -- SOURCE.blend OUTPUT.blend
This is a visual candidate, never an automatic production export.
"""

import json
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
original_triangles = sum(len(face.vertices) - 2 for face in mesh.polygons)
assert [key.name for key in mesh.shape_keys.key_blocks] == ["Basis", "Breathe"]
source_bm = bmesh.new()
source_bm.from_mesh(mesh)
source_surface = BVHTree.FromBMesh(source_bm)


def front_x(y, z):
    point, _, _, _ = source_surface.ray_cast(Vector((.7, y, z)), Vector((-1, 0, 0)))
    return point.x if point else None


bm = bmesh.new()
bm.from_mesh(mesh)
z_bottom, z_top = .092, .095
y_center, y_half_width = -.080, .027


def region_geometry():
    faces = [face for face in bm.faces if any(
        .28 < vertex.co.x < .42 and -.13 < vertex.co.y < -.025
        and .076 < vertex.co.z < .112 for vertex in face.verts
    )]
    return list(set(faces) | {edge for face in faces for edge in face.edges}
                | {vertex for face in faces for vertex in face.verts})


for height in (z_bottom, z_top):
    bmesh.ops.bisect_plane(
        bm, geom=region_geometry(), dist=1e-6,
        plane_co=(0, 0, height), plane_no=(0, 0, 1),
        clear_inner=False, clear_outer=False,
    )

mouth = bpy.data.materials.new("WB connected mouth band candidate")
mouth.diffuse_color = (.095, .047, .044, 1)
mouth.use_nodes = True
mouth.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
    .095, .047, .044, 1
)
mouth.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value = .9
mouth_index = len(mesh.materials)
mesh.materials.append(mouth)
band_faces = []
for face in bm.faces:
    midpoint = face.calc_center_median()
    if not (z_bottom + 1e-5 < midpoint.z < z_top - 1e-5
            and abs(midpoint.y - y_center) < y_half_width
            and midpoint.x > .30 and face.normal.x > .1):
        continue
    visible = front_x(midpoint.y, midpoint.z)
    if visible is not None and abs(midpoint.x - visible) < .008:
        face.material_index = mouth_index
        band_faces.append(face)
assert len(band_faces) >= 3, len(band_faces)

bm.to_mesh(mesh)
bm.free()
source_bm.free()
mesh.update()
key = body.shape_key_add(name="MouthOpen", from_mix=False)
affected = 0
max_lower_band_displacement = 0.0
for vertex in mesh.vertices:
    point = vertex.co
    lateral = max(0.0, 1 - ((point.y - y_center) / .055) ** 2)
    if point.z >= z_top:
        lower = 0.0
    elif point.z >= z_bottom:
        lower = (z_top - point.z) / (z_top - z_bottom)
    else:
        lower = max(0.0, min(1.0, (point.z - .035) / (z_bottom - .035)))
    forward = max(0.0, min(1.0, (point.x - .26) / .07))
    displacement = .017 * lateral * lower * forward
    if displacement > 1e-5:
        key.data[vertex.index].co.z -= displacement
        affected += 1
    if abs(point.z - z_bottom) < 1e-5:
        max_lower_band_displacement = max(max_lower_band_displacement, displacement)

report = {
    "source": str(source), "original_triangles": original_triangles,
    "triangles": sum(len(face.vertices) - 2 for face in mesh.polygons),
    "band_faces": len(band_faces), "affected_vertices": affected,
    "max_lower_band_displacement_m": round(max_lower_band_displacement, 6),
    "shape_keys": [item.name for item in mesh.shape_keys.key_blocks],
    "bones": len(body.parent.data.bones), "status": "visual_candidate_only",
}
assert report["bones"] == 31
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("MOUTH_BAND_CANDIDATE " + json.dumps(report))
