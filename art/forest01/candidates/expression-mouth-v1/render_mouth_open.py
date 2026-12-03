"""Render neutral, half and full MouthOpen against the same closeup camera."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector


source, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
for flag, object_name in (
    ("--face-texture", "WB_FS_continuous_face_panel"),
    ("--mouth-texture", "WB_FS_mouth_surface_panel_candidate"),
):
    if flag in sys.argv:
        image_path = Path(sys.argv[sys.argv.index(flag) + 1]).resolve()
        material = bpy.data.objects[object_name].data.materials[0]
        image_nodes = [node for node in material.node_tree.nodes
                       if node.type == "TEX_IMAGE" and node.image]
        assert len(image_nodes) == 1, (object_name, len(image_nodes))
        image_nodes[0].image = bpy.data.images.load(str(image_path), check_existing=True)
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
key_name = sys.argv[sys.argv.index("--key") + 1] if "--key" in sys.argv else "MouthOpen"
keys = [obj.data.shape_keys.key_blocks[key_name]
        for obj in bpy.data.objects if obj.type == "MESH" and obj.data.shape_keys
        and key_name in obj.data.shape_keys.key_blocks and not obj.hide_render]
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
        for key in keys:
            key.value = weight
        scene.render.filepath = str((output / f"{prefix}-{view}-{name}.png").resolve())
        bpy.ops.render.render(write_still=True)
