"""Render a matched closeup of Forest Spirit's hind sole at a 35° foreleg bend.

blender -b --python script/render-pet-hind-sole-bend.py -- INPUT.blend OUTPUT.png
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


source, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"].parent
arm.animation_data_create()
arm.animation_data.action = None
for bone in arm.pose.bones:
    bone.location = (0, 0, 0)
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (1, 0, 0, 0)
    bone.scale = (1, 1, 1)
for side in ("l", "r"):
    bone = arm.pose.bones[f"front_{side}_upper"]
    axis = bone.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 1, 0))
    bone.rotation_quaternion = Quaternion(axis, math.radians(35))

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
world = bpy.data.worlds.new("Hind sole review world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (
    0.22, 0.24, 0.23, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
light_data = bpy.data.lights.new("Hind sole softbox", "AREA")
light = bpy.data.objects.new("Hind sole softbox", light_data)
scene.collection.objects.link(light)
light.location = (1, -2, 2)
light_data.energy = 500
light_data.size = 2.5
center = Vector((-0.06, 0, -0.37))
camera_data = bpy.data.cameras.new("Hind sole side camera")
camera = bpy.data.objects.new("Hind sole side camera", camera_data)
scene.collection.objects.link(camera)
camera.location = center + Vector((0, -2, 0.28))
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = 0.42
scene.camera = camera
output.parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(output.resolve())
bpy.ops.render.render(write_still=True)
