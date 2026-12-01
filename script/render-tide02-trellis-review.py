"""Render Tide 02 TRELLIS.2 candidate from the approved review angles."""

import os
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
PREFIX = os.environ.get("TIDE02_REVIEW_PREFIX", "trellis2-tide-spirit-v1")
SOURCE = ROOT / "art/tide02/candidates" / f"{PREFIX}.glb"
OUT = ROOT / "art/tide02/candidates"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"]
points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
low = Vector(tuple(min(point[i] for point in points) for i in range(3)))
high = Vector(tuple(max(point[i] for point in points) for i in range(3)))
center = (low + high) / 2
radius = max(high - low) / 2

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("Tide02 review studio")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.7, 0.7, 0.7, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

light_data = bpy.data.lights.new("key", "AREA")
light = bpy.data.objects.new("key", light_data)
scene.collection.objects.link(light)
light.location = center + Vector((2 * radius, -3 * radius, 3 * radius))
light_data.energy = 350
light_data.shape = "DISK"
light_data.size = 3 * radius

camera_data = bpy.data.cameras.new("Tide02 review camera")
camera = bpy.data.objects.new("Tide02 review camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = radius * 2.6
views = {
    "front": (0, -1, 0.30),
    "left": (1, 0, 0.30),
    "back": (0, 1, 0.30),
    "right": (-1, 0, 0.30),
    "three-quarter": (0.75, -0.8, 0.35),
}
for name, direction in views.items():
    camera.location = center + Vector(direction).normalized() * radius * 4
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / f"{PREFIX}-{name}.png")
    bpy.ops.render.render(write_still=True)
print("TIDE02_REVIEW_VIEWS", list(views))
