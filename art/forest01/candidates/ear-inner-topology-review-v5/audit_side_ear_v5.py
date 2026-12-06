"""Separate appended ear leaves from inherited ear-root geometry in fixed views.

Run with Blender: -- SOURCE.blend OUTPUT_PREFIX [--no-render]. Render colors
are diagnostic only; the source .blend is never saved. Side pixel coordinates
refer to the 900-square fixed camera used by build_ear_inner_v5.py.
"""

import bpy
import hashlib
import json
import sys
from pathlib import Path
from mathutils import Vector


args = sys.argv[sys.argv.index("--") + 1 :]
no_render = "--no-render" in args
args = [arg for arg in args if arg != "--no-render"]
source, prefix = map(Path, args)
prefix.parent.mkdir(parents=True, exist_ok=True)
source_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
assert len(body.data.polygons) == 14663
original_body_face_count = 14567
appended_leaf_faces = 96

material = bpy.data.materials.new("diagnostic appended leaves")
material.diffuse_color = (1, 0, 0.8, 1)
material.use_nodes = True
nodes = material.node_tree.nodes
nodes.clear()
output = nodes.new("ShaderNodeOutputMaterial")
emission = nodes.new("ShaderNodeEmission")
emission.inputs["Color"].default_value = (1, 0, 0.8, 1)
emission.inputs["Strength"].default_value = 3
material.node_tree.links.new(emission.outputs[0], output.inputs["Surface"])
body.data.materials.append(material)
for polygon in body.data.polygons[original_body_face_count:]:
    polygon.material_index = len(body.data.materials) - 1

world = bpy.data.worlds.new("side source audit world")
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.8
scene.world = world
light_data = bpy.data.lights.new("side source audit key", "AREA")
light = bpy.data.objects.new("side source audit key", light_data)
scene.collection.objects.link(light)
light.location = (1.2, -1, 1.4)
light_data.energy = 300
light_data.size = 2
camera = scene.camera
camera.data.type = "ORTHO"
camera.data.ortho_scale = 0.62
scene.render.engine = "CYCLES"
scene.cycles.samples = 16
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
target = Vector((0.26, 0.07, 0.35))
for name, offset in (("front", (0.8, 0, 0.16)), ("side", (0.08, -0.8, 0.12))):
    camera.location = target + Vector(offset)
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(prefix.with_name(prefix.name + "-" + name + ".png").resolve())
    if not no_render:
        bpy.ops.render.render(write_still=True)

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
direction = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
uv = body.data.uv_layers.active.data
samples = []
for x, y in ((275, 610), (275, 635), (300, 635), (300, 660)):
    origin = camera.matrix_world @ Vector(((x / 900 - 0.5) * 0.62,
                                           (0.5 - y / 900) * 0.62, 0))
    hit, _point, _normal, face, obj, _matrix = scene.ray_cast(depsgraph, origin, direction)
    assert hit and obj == body, (x, y, face)
    polygon = body.data.polygons[face]
    assert face < original_body_face_count, (x, y, face)
    samples.append({
        "pixel": [x, y], "face": face,
        "uv": [round(sum(uv[loop].uv[axis] for loop in polygon.loop_indices) / 3, 6)
               for axis in (0, 1)],
        "source": "inherited_body",
    })

report = {
    "source": str(source), "source_sha256": source_sha256,
    "original_body_face_count": original_body_face_count,
    "appended_leaf_faces": appended_leaf_faces,
    "side_ear_root_samples": samples,
    "decision": "side_root_is_inherited_body_geometry_not_appended_leaves",
}
prefix.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("SIDE_EAR_SOURCE " + json.dumps(report), flush=True)
