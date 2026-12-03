"""Diagnostic UV repair for the white fragments visible behind new ear leaves."""

import bpy
import json
import sys
from collections import Counter
from pathlib import Path

from mathutils import Vector

blend_path, samples_path, output_path = map(Path, sys.argv[sys.argv.index("--") + 1 : sys.argv.index("--") + 4])
bpy.ops.wm.open_mainfile(filepath=str(blend_path.resolve()))
scene = bpy.context.scene
body = next(obj for obj in scene.objects if obj.type == "MESH")
samples = json.loads(samples_path.read_text())["rows"]
matches = [
    row for row in samples
    if row["object"] == body.name
    and 435 <= row["pixel"][0] <= 550
    and 460 <= row["pixel"][1] <= 655
    and (row["pixel"][1] <= 620 or row["pixel"][0] >= 450)
    and row["rgb"][0] * 255 > 185
    and (row["rgb"][0] - row["rgb"][1]) * 255 < 22
]
face_counts = Counter(row["face"] for row in matches)
uv_layer = body.data.uv_layers.active.data
peach_face = body.data.polygons[308]
peach_uv = sum((uv_layer[index].uv for index in peach_face.loop_indices), Vector((0, 0))) / len(peach_face.loop_indices)
for face_index in face_counts:
    for loop_index in body.data.polygons[face_index].loop_indices:
        uv_layer[loop_index].uv = peach_uv
body.data.update()

target = Vector((0.26, 0.07, 0.35))
camera = scene.camera
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("ear repaint review world")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.8
light_data = bpy.data.lights.new("ear repaint key", "AREA")
light = bpy.data.objects.new("ear repaint key", light_data)
scene.collection.objects.link(light)
light.location = (1.2, -1, 1.4)
light_data.energy = 300
light_data.size = 2
output_path.parent.mkdir(parents=True, exist_ok=True)
if "--no-render" not in sys.argv:
    for view, offset in (("front", (0.8, 0, 0.16)), ("threequarter", (0.68, -0.424, 0.16)),
                         ("side", (0.08, -0.8, 0.12))):
        camera.location = target + Vector(offset)
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(output_path.with_name(output_path.stem + "-" + view + ".png").resolve())
        bpy.ops.render.render(write_still=True)
report = {"source": str(blend_path), "selected_faces": sorted(face_counts), "selected_count": len(face_counts),
          "peach_uv": list(peach_uv), "status": "diagnostic_uv_repaint_only"}
output_path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print(f"REPAINT_OLD_EAR_LEAVES {len(face_counts)}", flush=True)
