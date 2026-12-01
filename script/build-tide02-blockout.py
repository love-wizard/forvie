"""Build Tide 02's editable silhouette blockout and four review renders.

Run from the repository root:
    blender -b --factory-startup --python script/build-tide02-blockout.py

This is a proportion and identity study. Its separate primitives, painted eye
surfaces and lack of a rig make it unsuitable as an animation mother asset.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "art" / "tide02" / "blockout-v1"
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.context.preferences.filepaths.save_version = 0

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.world.color = (0.35, 0.35, 0.35)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.view_settings.exposure = -0.2


def material(name: str, color: str, roughness: float = 0.8, emission: float = 0.0):
    rgba = tuple(int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)) + (1,)
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = rgba
    shader.inputs["Roughness"].default_value = roughness
    if emission:
        shader.inputs["Emission Color"].default_value = rgba
        shader.inputs["Emission Strength"].default_value = emission
    return mat


indigo = material("Tide02 | deep indigo", "#303B62")
teal = material("Tide02 | blue teal", "#4B94A2")
pearl = material("Tide02 | pearl", "#E9E5DD")
stone = material("Tide02 | dark stone", "#30394C")
eye_black = material("Tide02 | eyes", "#10182E", roughness=0.22)
glint = material("Tide02 | eye glints", "#FFFFFF", roughness=0.2)
glow = material("Tide02 | tide crescent", "#79E5DE", roughness=0.5, emission=0.25)
coral = material("Tide02 | coral", "#D58F83")
floor_mat = material("Review | warm gray", "#D9D5D1", roughness=1)


def ball(name: str, at, scale, mat, segments=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=at)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def tube(name: str, points, radius: float, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 20
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, co in zip(spline.points, points):
        point.co = (*co, 1)
    obj = bpy.data.objects.new(name, curve)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


# Character coordinates: front = -Y, up = +Z, origin at the paw plane.
body = ball("Body | continuous-volume target", (0, 0.05, 0.68), (0.49, 0.79, 0.44), teal)
body.data.materials.append(indigo)
for face in body.data.polygons:
    if face.center.z > 0.12:
        face.material_index = 1
ball("Chest bib", (0, -0.59, 0.66), (0.30, 0.16, 0.35), pearl)
ball("Head | broad round", (0, -0.77, 1.14), (0.52, 0.46, 0.46), indigo)
ball("Lower face", (0, -1.14, 0.99), (0.40, 0.115, 0.21), pearl)

for side, label in [(-1, "L"), (1, "R")]:
    ball(f"Ear {label} | short round", (side * 0.425, -0.76, 1.425), (0.13, 0.105, 0.125), indigo)
    ball(f"Ear inset {label}", (side * 0.455, -0.855, 1.425), (0.070, 0.018, 0.075), stone)
    ball(f"Muzzle lobe {label}", (side * 0.14, -1.19, 0.955), (0.20, 0.09, 0.13), pearl)
    ball(f"Eye {label} | replace with eyelid topology", (side * 0.225, -1.155, 1.20), (0.100, 0.032, 0.105), eye_black)
    ball(f"Eye glint {label}", (side * 0.195, -1.184, 1.24), (0.023, 0.006, 0.026), glint, 16, 10)
    for front, place in [(True, -0.48), (False, 0.52)]:
        tag = "front" if front else "hind"
        x = side * 0.36
        ball(f"Leg {tag} {label}", (x, place, 0.40), (0.155, 0.20, 0.34), teal)
        ball(f"Paw {tag} {label} | webbed", (x, place - 0.08, 0.105), (0.20, 0.235, 0.105), stone)
        for toe in range(3):
            dx = (toe - 1) * 0.095
            ball(f"Toe {tag} {label} {toe}", (x + dx, place - 0.26, 0.08), (0.057, 0.09, 0.057), stone, 16, 10)

ball("Nose", (0, -1.34, 1.005), (0.075, 0.052, 0.055), stone, 20, 12)
tube("Mouth seam", [(-0.10, -1.335, 0.91), (0, -1.35, 0.88), (0.10, -1.335, 0.91)], 0.008, stone)


def paddle_tail():
    # Width grows near the tip while height stays shallow: a true paddle silhouette.
    rings = [
        (0.68, 0.20, 0.18, 0.42),
        (0.89, 0.23, 0.13, 0.39),
        (1.12, 0.27, 0.13, 0.35),
        (1.36, 0.32, 0.125, 0.32),
        (1.60, 0.30, 0.11, 0.30),
        (1.78, 0.19, 0.09, 0.29),
        (1.84, 0.015, 0.02, 0.29),
    ]
    count = 16
    verts = []
    faces = []
    for y, width, height, z in rings:
        for n in range(count):
            a = 2 * math.pi * n / count
            verts.append((math.cos(a) * width, y, z + math.sin(a) * height))
    for row in range(len(rings) - 1):
        for n in range(count):
            nxt = (n + 1) % count
            a, b = row * count + n, row * count + nxt
            faces.append((a, b, b + count, a + count))
    faces.extend([tuple(reversed(range(count))), tuple((len(rings) - 1) * count + n for n in range(count))])
    mesh = bpy.data.meshes.new("Paddle tail mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Tail | broad flat paddle", mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(teal)
    for poly in mesh.polygons:
        poly.use_smooth = True
    mod = obj.modifiers.new("Smooth paddle", "SUBSURF")
    mod.levels = 2
    return obj


paddle_tail()


def forehead_y(x, z):
    value = 1 - (x / 0.52) ** 2 - ((z - 1.14) / 0.46) ** 2
    return -0.77 - 0.46 * math.sqrt(max(0.05, value)) - 0.012


# Soft U shaped crescent ribbon; actual facial topology is a later gate.
outer = [(-0.14, 1.405), (-0.105, 1.355), (-0.055, 1.325), (0, 1.315), (0.055, 1.325), (0.105, 1.355), (0.14, 1.405)]
inner = [(0.115, 1.405), (0.085, 1.382), (0.04, 1.368), (0, 1.365), (-0.04, 1.368), (-0.085, 1.382), (-0.115, 1.405)]
shape = outer + inner
verts = [(x, forehead_y(x, z), z) for x, z in shape]
mesh = bpy.data.meshes.new("Forehead crescent mesh")
mesh.from_pydata(verts, [], [tuple(range(len(verts)))])
mesh.update()
obj = bpy.data.objects.new("Forehead | cyan crescent", mesh)
scene.collection.objects.link(obj)
mesh.materials.append(glow)
solid = obj.modifiers.new("Visible crescent", "SOLIDIFY")
solid.thickness = 0.004

tube("Tail tip | tide arc", [(-0.20, 1.65, 0.395), (-0.10, 1.72, 0.385), (0, 1.75, 0.38), (0.10, 1.72, 0.385), (0.20, 1.65, 0.395)], 0.018, glow)

ball("Left shoulder | shell socket marker", (-0.48, -0.36, 0.87), (0.085, 0.085, 0.105), pearl, 20, 12)
tube("Left shoulder | small coral marker", [(-0.49, -0.36, 0.89), (-0.53, -0.35, 0.99), (-0.57, -0.36, 1.04)], 0.018, coral)

# Store the approved concept inside the Blender source for side-by-side work.
reference = bpy.data.images.load(str(ROOT / "art/tide02/references/tide-spirit-turnaround-concept-v1.png"), check_existing=True)
reference.name = "APPROVED Tide 02 turnaround 2026-11-29"
reference.pack()

bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.018))
floor = bpy.context.object
floor.name = "Review floor | exclude from game export"
floor.data.materials.append(floor_mat)

world = bpy.data.worlds.new("Warm studio")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.67, 0.68, 0.72, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.75

def area(name, location, energy, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector((0, 0, 0.75)) - obj.location).to_track_quat("-Z", "Y").to_euler()


area("Key light", (-3.5, -4, 6), 650, 5)
area("Rim light", (3, 3.5, 4), 450, 4)

camera_data = bpy.data.cameras.new("Orthographic review camera")
camera = bpy.data.objects.new("Orthographic review camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = 3.55
target = Vector((0, 0.12, 0.80))
views = {
    "front": (0, -5, 1.55),
    "left": (-5, 0, 1.55),
    "back": (0, 5, 1.55),
    "three-quarter": (-3.5, -4.2, 1.8),
}
for name, pos in views.items():
    camera.location = pos
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / f"tide02-blockout-{name}.png")
    bpy.ops.render.render(write_still=True)

# Save without the review floor and lights selected for clean manual editing.
for obj in bpy.context.selected_objects:
    obj.select_set(False)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "tide02-blockout-v1.blend"))

export_objects = [obj for obj in scene.objects if obj.type in {"MESH", "CURVE"} and obj != floor]
for obj in export_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = export_objects[0]
bpy.ops.export_scene.gltf(filepath=str(OUT / "tide02-blockout-v1.glb"), export_format="GLB", use_selection=True)

mesh_objects = [obj for obj in export_objects if obj.type == "MESH"]
audit = {
    "status": "silhouette blockout only; not rigged or animation-ready",
    "approved_reference": "art/tide02/references/tide-spirit-turnaround-concept-v1.png",
    "front_axis": "-Y",
    "up_axis": "+Z",
    "mesh_objects": len(mesh_objects),
    "mesh_triangles_before_modifiers": sum(len(poly.vertices) - 2 for obj in mesh_objects for poly in obj.data.polygons),
    "armatures": 0,
    "shape_keys": 0,
    "actions": 0,
    "review_views": list(views),
}
(OUT / "tide02-blockout-audit-v1.json").write_text(json.dumps(audit, indent=2) + "\n")
print("TIDE02_AUDIT", json.dumps(audit))
