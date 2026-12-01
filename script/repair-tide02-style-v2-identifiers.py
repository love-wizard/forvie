"""Repair Tide 02 v2 high-model identifiers without altering the raw GLB.

This is a visual shape-source pass. It does not retopologize, rig or animate.
"""

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "art/tide02/candidates/trellis2-tide-spirit-style-aligned-v2"
bpy.ops.wm.open_mainfile(filepath=str(BASE.with_name(BASE.name + "-source.blend")))
bpy.context.preferences.filepaths.save_version = 0
body = next(obj for obj in bpy.data.objects if obj.type == "MESH")

# glTF UV seams split vertices. Weld coincident positions to identify real islands,
# then delete only the spurious ornament on the character's right shoulder.
bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
unseen = set(bm.verts)
islands = []
while unseen:
    stack = [unseen.pop()]
    members = []
    while stack:
        vertex = stack.pop()
        members.append(vertex)
        for edge in vertex.link_edges:
            neighbor = edge.other_vert(vertex)
            if neighbor in unseen:
                unseen.remove(neighbor)
                stack.append(neighbor)
    islands.append(members)
removed = []
for members in islands:
    center = Vector(tuple(sum(v.co[axis] for v in members) / len(members)
                          for axis in range(3)))
    if len(members) < 2000 and center.x < -0.25 and -0.20 < center.y < -0.04 and -0.08 < center.z < 0.18:
        removed.append({"vertices": len(members), "center": list(center)})
        bmesh.ops.delete(bm, geom=members, context="VERTS")
bm.to_mesh(body.data)
bm.free()
body.data.update()

mark_material = bpy.data.materials.new("Tide 02 restrained cyan identifiers")
mark_material.diffuse_color = (0.22, 0.75, 0.72, 1)
mark_material.use_nodes = True
bsdf = mark_material.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (0.22, 0.75, 0.72, 1)
bsdf.inputs["Roughness"].default_value = 0.62
bsdf.inputs["Emission Color"].default_value = (0.08, 0.38, 0.36, 1)
bsdf.inputs["Emission Strength"].default_value = 0.28


def surface_point(x, y, z, direction):
    hit, location, normal, _ = body.ray_cast(Vector((x, y, z)), Vector(direction))
    if not hit:
        raise RuntimeError(f"Identifier point missed body at {(x, y, z)}")
    return location + normal * 0.006


def make_strip(name, samples):
    verts = []
    count = len(samples)
    for outer, inner in samples:
        verts.extend((outer, inner))
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
             for i in range(count - 1)]
    mesh = bpy.data.meshes.new(name + " mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mark_material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


forehead = []
tail = []
for step in range(33):
    u = step / 32
    angle = math.radians(45 + 270 * u)
    taper = max(0.08, math.sin(math.pi * u))
    # Frontal C, seen from -Y. Vary width to taper both ends.
    x_outer = 0.0 + 0.067 * math.cos(angle)
    z_outer = 0.385 + 0.055 * math.sin(angle)
    x_inner = (0.067 - 0.018 * taper) * math.cos(angle)
    z_inner = 0.385 + (0.055 - 0.018 * taper) * math.sin(angle)
    forehead.append((surface_point(x_outer, -1, z_outer, (0, 1, 0)),
                     surface_point(x_inner, -1, z_inner, (0, 1, 0))))

    # A U-shaped tail-tip crescent, viewed from above.
    tail_angle = math.pi * u
    x_outer = 0.15 + 0.087 * math.cos(tail_angle)
    y_outer = 0.405 + 0.04 * math.sin(tail_angle)
    x_inner = 0.15 + (0.087 - 0.019 * taper) * math.cos(tail_angle)
    y_inner = 0.405 + (0.04 - 0.015 * taper) * math.sin(tail_angle)
    tail.append((surface_point(x_outer, y_outer, 1, (0, 0, -1)),
                 surface_point(x_inner, y_inner, 1, (0, 0, -1))))

make_strip("Tide 02 forehead crescent", forehead)
make_strip("Tide 02 tail-tip crescent", tail)
blend = BASE.with_name(BASE.name + "-identifier-review.blend")
glb = BASE.with_name(BASE.name + "-identifier-review.glb")
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
bpy.ops.object.select_all(action="DESELECT")
for obj in bpy.data.objects:
    if obj.type == "MESH":
        obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", use_selection=True)
report = {
    "source": str(BASE.with_suffix(".glb").relative_to(ROOT)),
    "removed_wrong_side_ornament_islands": removed,
    "added_identifiers": ["Tide 02 forehead crescent", "Tide 02 tail-tip crescent"],
    "status": "visual_probe_only_rejected",
}
blend.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("TIDE02_IDENTIFIER_REVIEW " + json.dumps(report))
