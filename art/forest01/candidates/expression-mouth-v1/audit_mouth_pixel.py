"""Identify the evaluated surface and material visible at a review pixel.

Usage: blender -b --python audit_mouth_pixel.py -- SOURCE.blend VIEW X Y
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


source = Path(sys.argv[sys.argv.index("--") + 1])
view = sys.argv[sys.argv.index("--") + 2]
pixel_x, pixel_y = map(float, sys.argv[sys.argv.index("--") + 3:][:2])
assert view in {"front", "side"}
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
body.data.shape_keys.key_blocks["MouthOpen"].value = 1
center = Vector((.32, -.066, .16))
offset = {"front": (.68, -.424, .07), "side": (.10, -.8, .07)}[view]
camera = bpy.data.objects.new("audit camera", bpy.data.cameras.new("audit camera"))
scene.collection.objects.link(camera)
camera.location = center + Vector(offset)
camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = .27
bpy.context.view_layer.update()
u = (pixel_x / 700 - .5) * .27
v = (.5 - pixel_y / 700) * .27
origin = camera.matrix_world @ Vector((u, v, 0))
direction = camera.matrix_world.to_3x3() @ Vector((0, 0, -1))
hit, location, normal, face_index, obj, _ = scene.ray_cast(
    bpy.context.evaluated_depsgraph_get(), origin, direction, distance=3
)
assert hit
mesh = obj.data
face = mesh.polygons[face_index]
material = mesh.materials[face.material_index]
print("MOUTH_PIXEL " + json.dumps({
    "view": view, "pixel": [pixel_x, pixel_y],
    "object": obj.name, "face_index": face_index,
    "material": material.name, "material_index": face.material_index,
    "location": list(location), "normal": list(normal),
}))
