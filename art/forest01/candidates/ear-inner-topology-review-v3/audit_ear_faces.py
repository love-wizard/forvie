"""Locate mobile ear faces behind the added white leaves in screen space."""

import bpy
import json
import sys
from pathlib import Path

from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

source = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
output = Path(sys.argv[sys.argv.index("--") + 2]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene = bpy.context.scene
body = next(obj for obj in scene.objects if obj.type == "MESH")
camera = scene.camera
target = Vector((0.26, 0.07, 0.35))
camera.location = target + Vector((0.8, 0.0, 0.16))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()

texture = next(
    node.image
    for material in body.data.materials
    if material and material.use_nodes
    for node in material.node_tree.nodes
    if node.type == "TEX_IMAGE" and node.image is not None
)
texture.pixels[0]  # Load packed pixels before sampling.
width, height = texture.size
uv_layer = body.data.uv_layers.active.data

rows = []
for face in body.data.polygons:
    center = body.matrix_world @ face.center
    projected = world_to_camera_view(scene, camera, center)
    px, py = round(projected.x * 900), round((1 - projected.y) * 900)
    if not (415 <= px <= 585 and 400 <= py <= 680):
        continue
    uv = sum((uv_layer[index].uv for index in face.loop_indices), Vector((0, 0))) / len(face.loop_indices)
    u = min(width - 1, max(0, round(uv.x * (width - 1))))
    v = min(height - 1, max(0, round(uv.y * (height - 1))))
    index = (v * width + u) * 4
    rgb = tuple(round(float(texture.pixels[index + channel]), 3) for channel in range(3))
    rows.append({"face": face.index, "pixel": [px, py], "uv": [round(uv.x, 5), round(uv.y, 5)], "rgb": rgb,
                 "material": face.material_index, "area": round(face.area, 7)})

rows.sort(key=lambda row: (row["pixel"][1], row["pixel"][0]))
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps({"source": str(source), "texture": texture.name, "face_count": len(rows), "faces": rows}, indent=2) + "\n")
print(f"AUDIT_EAR_FACES {len(rows)} {output}", flush=True)
