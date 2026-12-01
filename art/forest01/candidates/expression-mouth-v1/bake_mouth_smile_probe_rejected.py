"""Bake the smile diagnostic to a standalone mouth-panel atlas for review."""

import json
import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
panel = bpy.data.objects["WB_FS_mouth_surface_panel_candidate"]
bpy.ops.object.select_all(action="DESELECT")
panel.select_set(True)
bpy.context.view_layer.objects.active = panel
mesh = panel.data
original_uv_name = mesh.uv_layers.active.name
atlas = mesh.uv_layers.new(name="Mouth panel atlas")
mesh.uv_layers.active_index = len(mesh.uv_layers) - 1
atlas.active_render = True
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=.015)
bpy.ops.object.mode_set(mode="OBJECT")

material = mesh.materials[0]
nodes, links = material.node_tree.nodes, material.node_tree.links
image_node = nodes["Image Texture"]
uv = nodes.new("ShaderNodeUVMap")
uv.uv_map = original_uv_name
links.new(uv.outputs["UV"], image_node.inputs["Vector"])
mix = next(node for node in nodes if node.type == "MIX_RGB")
output = next(node for node in nodes if node.type == "OUTPUT_MATERIAL")
emission = nodes.new("ShaderNodeEmission")
links.new(emission.outputs[0], output.inputs["Surface"])
target.parent.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 8


def bake(name, color_socket):
    image = bpy.data.images.new(name, width=1024, height=1024, alpha=False)
    image.generated_color = (0.7, 0.7, 0.7, 1)
    target_node = nodes.new("ShaderNodeTexImage")
    target_node.image = image
    nodes.active = target_node
    links.new(color_socket, emission.inputs["Color"])
    bpy.ops.object.bake(type="EMIT", margin=8)
    image.filepath_raw = str(target.with_name(name + ".png").resolve())
    image.file_format = "PNG"
    image.save()
    nodes.remove(target_node)
    return image


neutral = bake("mouth-panel-neutral-atlas-v1", image_node.outputs["Color"])
smile = bake("mouth-panel-smile-atlas-v1", mix.outputs["Color"])
links.new(nodes.new("ShaderNodeTexImage").outputs["Color"], emission.inputs["Color"])
active = next(node for node in nodes if node.type == "TEX_IMAGE" and node.image is None)
active.image = smile
mesh.uv_layers.active_index = len(mesh.uv_layers) - 1
atlas.active_render = True
report = {
    "source": str(source),
    "atlas_uv": atlas.name,
    "neutral_texture": neutral.filepath_raw,
    "smile_texture": smile.filepath_raw,
    "panel_faces": len(mesh.polygons),
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
