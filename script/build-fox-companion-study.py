"""Add small, bone-attached Forest 01 forms to the realistic fox candidate.

Run after render-fox-base-review.py -- --moss --turntable:
    blender -b --python script/build-fox-companion-study.py

This is a reversible proportion study, not a production character export.
"""

from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "art/forest01/fox-base"
bpy.ops.wm.open_mainfile(filepath=str(BASE / "fox-moss-color-study.blend"))
scene = bpy.context.scene
scene.frame_set(250)
armature = next(obj for obj in scene.objects if obj.type == "ARMATURE")
HEAD = "Fox_ Head_016"
NECK = "Fox_ Neck1_014"


def material(name, color, metallic=0.0, roughness=0.8):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    surface = mat.node_tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (*color, 1)
    surface.inputs["Metallic"].default_value = metallic
    surface.inputs["Roughness"].default_value = roughness
    return mat


bark = material("Forest twig · warm bark", (0.12, 0.075, 0.037))
leaf = material("Forest leaf · muted olive", (0.16, 0.27, 0.105))
vein = material("Forest leaf · vein", (0.43, 0.40, 0.17))
gold = material("Forest pendant · antique gold", (0.62, 0.40, 0.11), metallic=0.72, roughness=0.32)
amber = material("Forest pendant · amber", (0.70, 0.31, 0.055), metallic=0.20, roughness=0.23)


def attach(obj, bone):
    bpy.context.view_layer.update()
    world = obj.matrix_world.copy()
    obj.parent = armature
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    obj.matrix_world = world
    return obj


def twig_segment(name, start, end, bottom_radius, tip_radius, bone=HEAD, mat=bark):
    start, end = Vector(start), Vector(end)
    direction = end - start
    bpy.ops.mesh.primitive_cone_add(
        vertices=10,
        radius1=bottom_radius,
        radius2=tip_radius,
        depth=direction.length,
        location=(start + end) / 2,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return attach(obj, bone)


def small_leaf(name, start, end, half_width, bone=HEAD):
    start, end = Vector(start), Vector(end)
    axis = end - start
    across = Vector((-axis.z, 0, axis.x)).normalized() * half_width
    mid = start.lerp(end, 0.48)
    front = Vector((0, -0.006, 0))
    verts = [start, mid - across, mid + front, mid + across, end,
             mid + Vector((0, 0.003, 0))]
    faces = [(0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3),
             (0, 5, 1), (0, 3, 5), (1, 5, 4), (3, 4, 5)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(leaf)
    attach(obj, bone)
    twig_segment(name + " vein", start, end, 0.0015, 0.0005, bone, vein)
    return obj


# Small branches grow from behind the ears. The proportions are deliberately
# restrained; the fox's anatomy and expression remain the first read.
center_x = -0.104
for sign, side in [(-1, "left"), (1, "right")]:
    base = (center_x + sign * 0.065, -0.466, 0.503)
    knee = (center_x + sign * 0.095, -0.447, 0.548)
    tip = (center_x + sign * 0.128, -0.420, 0.610)
    twig_segment(f"{side} antler base", base, knee, 0.006, 0.004)
    twig_segment(f"{side} antler tip", knee, tip, 0.004, 0.0015)
    branch = (center_x + sign * 0.141, -0.440, 0.573)
    twig_segment(f"{side} antler branch", knee, branch, 0.0032, 0.0008)
    small_leaf(
        f"{side} antler leaf",
        (center_x + sign * 0.120, -0.438, 0.568),
        (center_x + sign * 0.152, -0.435, 0.586),
        0.008,
    )

# A small amber pendant sits below the throat, rather than covering the fur.
pendant_center = Vector((center_x, -0.441, 0.284))
pendant_offsets = [
    (0, -0.005, 0.038), (-0.027, -0.005, 0.011),
    (-0.019, -0.005, -0.024), (0, -0.005, -0.038),
    (0.019, -0.005, -0.024), (0.027, -0.005, 0.011),
    (0, -0.017, 0),
]
pendant_vertices = [pendant_center + Vector(offset) * 0.62 for offset in pendant_offsets]
pendant_faces = [(i, (i + 1) % 6, 6) for i in range(6)]
mesh = bpy.data.meshes.new("Amber pendant mesh")
mesh.from_pydata(pendant_vertices, [], pendant_faces)
mesh.update()
pendant = bpy.data.objects.new("Amber pendant", mesh)
scene.collection.objects.link(pendant)
pendant.data.materials.append(amber)
attach(pendant, NECK)
for i in range(6):
    twig_segment(
        f"Pendant gold rim {i}",
        pendant_vertices[i] + Vector((0, -0.001, 0)),
        pendant_vertices[(i + 1) % 6] + Vector((0, -0.001, 0)),
        0.0015, 0.0015, NECK, gold,
    )
twig_segment(
    "Pendant loop", (center_x, -0.442, 0.314), (center_x, -0.446, 0.307),
    0.0022, 0.0022, NECK, gold,
)

camera = scene.camera
target = Vector((-0.104, 0, 0.21))
views = {
    "front": (0, -1.8, 0.56),
    "right": (1.8, 0, 0.56),
    "back": (0, 1.8, 0.56),
    "left": (-1.8, 0, 0.56),
}
for name, position in views.items():
    camera.location = position
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = 0.92 if name in {"front", "back"} else 1.43
    scene.render.filepath = str(BASE / f"forest-study-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)

scene.render.filepath = str(BASE / "forest-study-front.png")
camera.location = views["front"]
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.ortho_scale = 0.92
bpy.ops.wm.save_as_mainfile(filepath=str(BASE / "fox-forest-study.blend"))
