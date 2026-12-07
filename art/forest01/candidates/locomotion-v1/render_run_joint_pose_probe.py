"""Render fixed views of a locomotion pose candidate for visual review."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


arguments = sys.argv[sys.argv.index("--") + 1:]
source, output = map(Path, arguments[:2])
shoulder_closeup = "--shoulder-closeup" in arguments[2:]
tail_closeup = "--tail-closeup" in arguments[2:]
assert not (shoulder_closeup and tail_closeup)
all_frames = "--all-frames" in arguments[2:]
frame_override = next((arg.split("=", 1)[1] for arg in arguments[2:]
                       if arg.startswith("--frames=")), None)
assert not (all_frames and frame_override)
root = Path(__file__).resolve().parents[4]
profile = json.loads((root / "art/forest01/motion-profile-v1.json").read_text())
camera_config = profile["review_camera"]
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.render.resolution_x = scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Run pose review world")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes.get("Background")
background.inputs["Color"].default_value = (0.75, 0.75, 0.75, 1)
background.inputs["Strength"].default_value = 0.8
light_data = bpy.data.lights.new("Run pose review light", "AREA")
light = bpy.data.objects.new("Run pose review light", light_data)
scene.collection.objects.link(light)
light.location = (2, -3, 3)
light_data.energy = 350
light_data.size = 3
camera_data = bpy.data.cameras.new("Run pose review camera")
camera = bpy.data.objects.new("Run pose review camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = (0.34 if shoulder_closeup else 0.70 if tail_closeup
                           else camera_config["ortho_scale"])
center = Vector((0.23, 0, -0.12) if shoulder_closeup else
                (-0.20, 0, -0.22) if tail_closeup else camera_config["center"])
output.mkdir(parents=True, exist_ok=True)
for view in ("side", "threequarter"):
    offset = (Vector(camera_config["front_offset"]) +
              Vector(camera_config["side_offset"])) * 0.5 if view == "threequarter" \
             else Vector(camera_config["side_offset"])
    camera.location = center + offset
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    frames = (range(scene.frame_start, scene.frame_end + 1) if all_frames else
              [int(value) for value in frame_override.split(",")] if frame_override else
              (1, 9, 21))
    assert all(scene.frame_start <= frame <= scene.frame_end for frame in frames)
    for frame in frames:
        scene.frame_set(frame)
        scene.render.filepath = str((output / f"{view}-{frame:03d}.png").resolve())
        bpy.ops.render.render(write_still=True)
