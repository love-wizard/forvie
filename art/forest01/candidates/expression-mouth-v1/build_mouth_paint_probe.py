"""Prototype a view-stable mouth mark on the extracted, skinned surface."""

import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
panel = bpy.data.objects["WB_FS_mouth_surface_panel_candidate"]
material = panel.data.materials[0].copy()
material.name = "WB mouth paint candidate"
panel.data.materials.clear()
panel.data.materials.append(material)
nodes = material.node_tree.nodes
links = material.node_tree.links
image = nodes["Image Texture"]
principled = nodes["Principled BSDF"]

geometry = nodes.new("ShaderNodeNewGeometry")
separate = nodes.new("ShaderNodeSeparateXYZ")
links.new(geometry.outputs["Position"], separate.inputs["Vector"])


def math_node(operation, left, right):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    for index, value in enumerate((left, right)):
        if isinstance(value, (int, float)):
            node.inputs[index].default_value = value
        else:
            links.new(value, node.inputs[index])
    return node.outputs[0]


y = math_node("DIVIDE", math_node("SUBTRACT", separate.outputs["Y"], -.080), .018)
z = math_node("DIVIDE", math_node("SUBTRACT", separate.outputs["Z"], .089), .014)
radius = math_node("ADD", math_node("MULTIPLY", y, y), math_node("MULTIPLY", z, z))
edge = nodes.new("ShaderNodeMapRange")
edge.clamp = True
edge.inputs["From Min"].default_value = .72
edge.inputs["From Max"].default_value = 1.02
edge.inputs["To Min"].default_value = 1
edge.inputs["To Max"].default_value = 0
links.new(radius, edge.inputs["Value"])
front_fade = nodes.new("ShaderNodeMapRange")
front_fade.clamp = True
front_fade.inputs["From Min"].default_value = .355
front_fade.inputs["From Max"].default_value = .380
links.new(separate.outputs["X"], front_fade.inputs["Value"])
mask = math_node("MULTIPLY", edge.outputs["Result"], front_fade.outputs["Result"])
mix = nodes.new("ShaderNodeMixRGB")
mix.blend_type = "MIX"
mix.inputs[2].default_value = (.018, .006, .009, 1)
links.new(mask, mix.inputs[0])
links.new(image.outputs["Color"], mix.inputs[1])
links.new(mix.outputs["Color"], principled.inputs["Base Color"])

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
