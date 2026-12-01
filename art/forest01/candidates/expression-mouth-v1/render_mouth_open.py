"""Render neutral, half and full MouthOpen against the same closeup camera."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector


source, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
phone_frame = "--phone-frame" in sys.argv
scene.render.resolution_x = 390 if phone_frame else 700
scene.render.resolution_y = 844 if phone_frame else 700
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Mouth review world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
light_data = bpy.data.lights.new("Mouth review softbox", "AREA")
light = bpy.data.objects.new("Mouth review softbox", light_data)
scene.collection.objects.link(light)
light.location = (0.8, -1.3, 1.2)
light_data.energy, light_data.size = 280, 1.5
camera_data = bpy.data.cameras.new("Mouth review camera")
camera = bpy.data.objects.new("Mouth review camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = 1.8 if phone_frame else 0.27
center = Vector((0, 0, 0)) if phone_frame else Vector((0.32, -0.066, 0.16))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
key_name = sys.argv[sys.argv.index("--key") + 1] if "--key" in sys.argv else "MouthOpen"
key = body.data.shape_keys.key_blocks.get(key_name)
neutral_only = "--neutral-only" in sys.argv
prefix = "mouth" if key_name == "MouthOpen" else key_name.lower()
views = (("front", (1.4, -0.85, 0.15)), ("side", (0.15, -1.6, 0.15))) if phone_frame else (
    ("front", (0.68, -0.424, 0.07)), ("side", (0.10, -0.8, 0.07))
)
for view, offset in views:
    camera.location = center + Vector(offset)
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    states = (("neutral", 0),) if neutral_only else (("neutral", 0), ("half", 0.5), ("open", 1))
    for name, weight in states:
        if key is not None:
            key.value = weight
        scene.render.filepath = str((output / f"{prefix}-{view}-{name}.png").resolve())
        bpy.ops.render.render(write_still=True)
