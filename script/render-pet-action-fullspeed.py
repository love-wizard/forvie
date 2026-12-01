"""Render every frame of a pet action from one fixed camera for motion review.

Usage: blender --python-exit-code 1 -b --python script/render-pet-action-fullspeed.py -- SOURCE.blend PROFILE.json ACTION_NAME OUTPUT_DIR [front|side|threequarter] [size]
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


args = sys.argv[sys.argv.index("--") + 1:]
if len(args) < 4 or len(args) > 6:
    raise SystemExit(__doc__)
source, profile_path, action_name, output_dir = args[:4]
view = args[4] if len(args) > 4 else "threequarter"
size = int(args[5]) if len(args) > 5 else 320
if view not in {"front", "side", "threequarter"} or not 128 <= size <= 1024:
    raise ValueError("Invalid camera view or render size")
output_dir = Path(output_dir)
output_dir.mkdir(parents=True, exist_ok=True)
profile = json.loads(Path(profile_path).read_text())
bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]
action = bpy.data.actions[action_name]
arm.animation_data_create()
arm.animation_data.action = action
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = size
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
world = bpy.data.worlds.new("Full speed pet review")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (.68, .68, .68, 1)
light_data = bpy.data.lights.new("Full speed pet review light", "AREA")
light = bpy.data.objects.new("Full speed pet review light", light_data)
scene.collection.objects.link(light)
light.location = (2, -3, 3)
light_data.energy, light_data.size = 350, 3
camera_data = bpy.data.cameras.new("Full speed pet review camera")
camera = bpy.data.objects.new("Full speed pet review camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
config = profile["review_camera"]
camera_data.ortho_scale = config["ortho_scale"]
center = Vector(config["center"])
if view == "threequarter":
    offset = (Vector(config["front_offset"]) + Vector(config["side_offset"])) * 0.5
else:
    offset = Vector(config[view + "_offset"])
camera.location = center + offset
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
first, last = [int(value) for value in action.frame_range]
scene.frame_start, scene.frame_end = first, last
frames = []
for frame in range(first, last + 1):
    scene.frame_set(frame)
    path = output_dir / f"frame-{frame:03d}.png"
    scene.render.filepath = str(path.resolve())
    bpy.ops.render.render(write_still=True)
    frames.append(path.name)
manifest = {"source": source, "action": action_name, "view": view,
            "fps": scene.render.fps, "frames": [first, last],
            "size": size, "images": frames}
(output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
print("PET_FULLSPEED_REVIEW " + json.dumps({
    "action": action_name, "view": view, "frames": len(frames),
    "output_dir": str(output_dir)}))
