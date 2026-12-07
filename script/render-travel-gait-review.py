"""Render three gait cycles with root travel chosen by a contact audit.

blender -b --python script/render-travel-gait-review.py -- gait.blend profile.json contact.json prefix
This is fixed-camera visual evidence, not a gameplay movement controller.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


arguments = sys.argv[sys.argv.index("--") + 1:]
source, profile_path, contact_path, output_prefix = map(Path, arguments[:4])
transition = next((value.split("=", 1)[1] for value in arguments[4:]
                   if value.startswith("--transition=")), None)
assert transition in {None, "start", "stop"}
view = next((value.split("=", 1)[1] for value in arguments[4:]
             if value.startswith("--view=")), "side")
assert view in {"side", "threequarter"}
profile = json.loads(profile_path.read_text())
audit = json.loads(contact_path.read_text())
assert Path(audit["profile"]).resolve() == profile_path.resolve()
if transition is None:
    assert Path(audit["source"]).resolve() == source.resolve()
speed = audit["solved_root_speed_mps"]
assert 0 < speed < (1.5 if profile.get("gait") == "run" else 0.2)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene

# Parent the whole rig and its world-space IK controls to one travel node.
# Moving only the armature would leave planted targets behind and corrupt the pose.
path = bpy.data.objects.new("WB_review_visual_travel", None)
scene.collection.objects.link(path)
for obj in list(scene.objects):
    if obj != path and obj.parent is None and obj.type in {"ARMATURE", "MESH", "EMPTY"}:
        world = obj.matrix_world.copy()
        obj.parent = path
        obj.matrix_world = world

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = 360
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("Travel review world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.22, 0.24, 0.23, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
floor_material = bpy.data.materials.new("Travel review floor")
floor_material.diffuse_color = (0.27, 0.29, 0.26, 1)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, profile["floor_z_m"] - 0.012))
bpy.context.object.data.materials.append(floor_material)
light_data = bpy.data.lights.new("Travel review softbox", "AREA")
light = bpy.data.objects.new("Travel review softbox", light_data)
scene.collection.objects.link(light)
light.location = (1, -2, 2)
light_data.energy = 500
light_data.size = 2.5
center = Vector((0.60 if profile.get("gait") == "run" else 0.13, 0, -0.03))
camera_data = bpy.data.cameras.new("Travel review camera")
camera = bpy.data.objects.new("Travel review camera", camera_data)
scene.collection.objects.link(camera)
camera.location = center + (Vector((1.0, -1.7, 0.36)) if view == "threequarter"
                            else Vector((0, -2, 0.36)))
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = 2.2 if profile.get("gait") == "run" else 1.35
scene.camera = camera

output_prefix.parent.mkdir(parents=True, exist_ok=True)
cycle = profile["frames"] - 1
total = cycle * 3 + 1 if transition is None else cycle + 1
for index in range(total):
    scene.frame_set(1 + index % cycle if transition is None else index + 1)
    if transition is None:
        advance = speed * index / profile["fps"]
    else:
        t = index / cycle
        integral = t ** 3 - 0.5 * t ** 4
        advance = speed * cycle / profile["fps"] * (
            integral if transition == "start" else t - integral
        )
    path.location.x = advance
    bpy.context.view_layer.update()
    scene.render.filepath = str(output_prefix) + f"-{index:03d}.png"
    bpy.ops.render.render(write_still=True)
print(f"TRAVEL_REVIEW frames={total} speed_mps={speed} transition={transition} view={view}")
