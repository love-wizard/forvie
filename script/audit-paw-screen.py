"""Measure how a raised paw reads in a fixed review camera.

blender -b --python script/audit-paw-screen.py -- SOURCE.blend PROFILE.json ACTION VIEW OUTPUT.json
This is a projection diagnostic, not a visual acceptance test.
"""

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


source, profile_path, action_name, view, output = sys.argv[sys.argv.index("--") + 1:]
if view not in {"front", "side", "threequarter"}:
    raise ValueError(f"Unknown review view: {view}")
profile = json.loads(Path(profile_path).read_text())
bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()))
scene = bpy.context.scene
scene.render.resolution_x = scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
arm = bpy.data.objects[profile["armature"]]
action = bpy.data.actions[action_name]
arm.animation_data_create()
arm.animation_data.action = action
camera_profile = profile["review_camera"]
center = Vector(camera_profile["center"])
if view == "threequarter":
    offset = (Vector(camera_profile["front_offset"]) +
              Vector(camera_profile["side_offset"])) * 0.5
else:
    offset = Vector(camera_profile[view + "_offset"])
camera_data = bpy.data.cameras.new("Paw projection audit")
camera_data.type = "ORTHO"
camera_data.ortho_scale = camera_profile["ortho_scale"]
camera = bpy.data.objects.new("Paw projection audit", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = center + offset
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()

paws = {alias: profile["bone_map"][alias] for alias in profile["paw_bones"]}
raised = "front_r_paw"
assert raised in paws


def samples():
    points = {alias: arm.matrix_world @ arm.pose.bones[bone].tail
              for alias, bone in paws.items()}
    pixels = {alias: world_to_camera_view(scene, camera, point)
              for alias, point in points.items()}
    return points, pixels


first, last = [int(frame) for frame in action.frame_range]
scene.frame_set(first)
origin_world, origin_screen = samples()
peak_frame = first
peak_height = float("-inf")
for frame in range(first, last + 1):
    scene.frame_set(frame)
    world, _ = samples()
    height = world[raised].z - origin_world[raised].z
    if height > peak_height:
        peak_height, peak_frame = height, frame
scene.frame_set(peak_frame)
peak_world, peak_screen = samples()
raised_screen = peak_screen[raised]
supports = {alias: point for alias, point in peak_screen.items() if alias != raised}
report = {
    "source": source,
    "action": action_name,
    "view": view,
    "peak_frame": peak_frame,
    "world_lift_m": round(peak_height, 6),
    "screen_lift_fraction": round(raised_screen.y - origin_screen[raised].y, 6),
    "screen_separation_from_supports": {
        alias: round(((raised_screen.x - point.x) ** 2 +
                      (raised_screen.y - point.y) ** 2) ** 0.5, 6)
        for alias, point in supports.items()
    },
    "rest_world_tip": [round(value, 6) for value in origin_world[raised]],
    "peak_world_tip": [round(value, 6) for value in peak_world[raised]],
}
Path(output).write_text(json.dumps(report, indent=2) + "\n")
print("PAW_SCREEN_AUDIT " + json.dumps(report))
