"""Map visible front-view ear pixels to source face IDs for local bake repair."""

import bpy
import json
import sys
from pathlib import Path

from mathutils import Vector

blend_path, image_path, output_path = map(Path, sys.argv[sys.argv.index("--") + 1 : sys.argv.index("--") + 4])
bpy.ops.wm.open_mainfile(filepath=str(blend_path.resolve()))
scene = bpy.context.scene
camera = scene.camera
target = Vector((0.26, 0.07, 0.35))
camera.location = target + Vector((0.8, 0.0, 0.16))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
direction = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
image = bpy.data.images.load(str(image_path.resolve()), check_existing=False)
width, height = image.size
pixels = [0.0] * (width * height * 4)
image.pixels.foreach_get(pixels)
rows = []
for py in range(450, 646, 5):
    for px in range(425, 566, 5):
        origin = camera.matrix_world @ Vector(((px / 900 - 0.5) * 0.62, (0.5 - py / 900) * 0.62, 0))
        hit, position, normal, face, obj, _ = scene.ray_cast(depsgraph, origin, direction)
        if not hit:
            continue
        index = (((height - 1 - py) * width) + px) * 4
        rows.append({"pixel": [px, py], "rgb": [round(pixels[index + k], 3) for k in range(3)],
                     "object": obj.name, "face": face})
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps({"rows": rows}, indent=2) + "\n")
print(f"VISIBLE_EAR_SAMPLES {len(rows)} {output_path}", flush=True)
