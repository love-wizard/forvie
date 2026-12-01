"""Diagnostic thin smile on the extracted mouth panel; not an approved asset."""

import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
panel = bpy.data.objects["WB_FS_mouth_surface_panel_candidate"]
material = panel.data.materials[0].copy()
material.name = "WB mouth smile diagnostic"
panel.data.materials.clear()
panel.data.materials.append(material)
nodes, links = material.node_tree.nodes, material.node_tree.links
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


u = math_node("DIVIDE", math_node("ADD", separate.outputs["Y"], .080), .025)
u2 = math_node("MULTIPLY", u, u)
curve = math_node("ADD", .085, math_node("MULTIPLY", u2, .008))
distance = math_node("ABSOLUTE", math_node("SUBTRACT", separate.outputs["Z"], curve), 0)
width = nodes.new("ShaderNodeMapRange")
width.clamp = True
width.inputs["From Min"].default_value = .0012
width.inputs["From Max"].default_value = .0032
width.inputs["To Min"].default_value = 1
width.inputs["To Max"].default_value = 0
links.new(distance, width.inputs["Value"])
extent = nodes.new("ShaderNodeMapRange")
extent.clamp = True
extent.inputs["From Min"].default_value = .65
extent.inputs["From Max"].default_value = 1.1
extent.inputs["To Min"].default_value = 1
extent.inputs["To Max"].default_value = 0
links.new(u2, extent.inputs["Value"])
front = nodes.new("ShaderNodeMapRange")
front.clamp = True
front.inputs["From Min"].default_value = .345
front.inputs["From Max"].default_value = .375
links.new(separate.outputs["X"], front.inputs["Value"])
mask = math_node("MULTIPLY", math_node("MULTIPLY", width.outputs["Result"], extent.outputs["Result"]), front.outputs["Result"])
mix = nodes.new("ShaderNodeMixRGB")
mix.blend_type = "MIX"
mix.inputs[2].default_value = (.115, .062, .047, 1)
links.new(mask, mix.inputs[0])
links.new(image.outputs["Color"], mix.inputs[1])
links.new(mix.outputs["Color"], principled.inputs["Base Color"])
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
