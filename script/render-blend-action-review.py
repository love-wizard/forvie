"""Render fixed-camera action review frames with a visible floor.

blender -b --python script/render-blend-action-review.py -- input.blend prefix
  --floor-z -0.512 --frames 1,13,25,37,49 --view side
"""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector


parser = argparse.ArgumentParser()
parser.add_argument("blend", type=Path)
parser.add_argument("output_prefix", type=Path)
parser.add_argument("--frames", default="")
parser.add_argument("--all", action="store_true")
parser.add_argument("--floor-z", type=float, required=True)
parser.add_argument("--scale", type=float, default=1.35)
parser.add_argument("--size", type=int, default=480)
parser.add_argument("--view", choices=("side", "threequarter"), default="side")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = args.size
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

world = bpy.data.worlds.new("Action review world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.22, 0.24, 0.23, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

floor_material = bpy.data.materials.new("Action review floor")
floor_material.diffuse_color = (0.27, 0.29, 0.26, 1)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, args.floor_z))
bpy.context.object.data.materials.append(floor_material)

light_data = bpy.data.lights.new("Action review softbox", "AREA")
light = bpy.data.objects.new("Action review softbox", light_data)
scene.collection.objects.link(light)
light.location = (1, -2, 2)
light_data.energy = 500
light_data.size = 2.5

center = Vector((0.03, 0, -0.03))
offset = Vector((0, -2, 0.36) if args.view == "side" else (1.35, -2, 0.6))
camera_data = bpy.data.cameras.new("Action review camera")
camera = bpy.data.objects.new("Action review camera", camera_data)
scene.collection.objects.link(camera)
camera.location = center + offset
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = args.scale
scene.camera = camera

frames = range(scene.frame_start, scene.frame_end + 1) if args.all else [
    int(frame) for frame in args.frames.split(",") if frame
]
if not frames:
    raise ValueError("Supply --frames or --all")
args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
for frame in frames:
    scene.frame_set(frame)
    scene.render.filepath = str(args.output_prefix) + f"-{args.view}-{frame:03d}.png"
    bpy.ops.render.render(write_still=True)
print(f"REVIEW_FRAMES {len(frames)}")
