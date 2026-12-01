"""Render a fixed phone-framed open/close cycle from an editable MouthOpen key."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector


source, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
output.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.render.resolution_x = 390
scene.render.resolution_y = 844
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.world = bpy.data.worlds.new("Mouth transition world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
light_data = bpy.data.lights.new("Mouth transition softbox", "AREA")
light = bpy.data.objects.new("Mouth transition softbox", light_data)
scene.collection.objects.link(light)
light.location = (0.8, -1.3, 1.2)
light_data.energy, light_data.size = 280, 1.5
camera_data = bpy.data.cameras.new("Mouth transition camera")
camera = bpy.data.objects.new("Mouth transition camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = 1.8
center = Vector((0, 0, 0))
camera.location = center + Vector((1.4, -0.85, 0.15))
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
key = body.data.shape_keys.key_blocks["MouthOpen"]
for frame, value in ((1, 0), (7, 0), (13, 0.5), (19, 1), (25, 1), (31, 0.5), (37, 0)):
    key.value = value
    key.keyframe_insert(data_path="value", frame=frame)
scene.frame_start = 1
scene.frame_end = 37
scene.render.fps = 24
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str((output.parent / "mouth-transition-").resolve())
bpy.ops.render.render(animation=True)
