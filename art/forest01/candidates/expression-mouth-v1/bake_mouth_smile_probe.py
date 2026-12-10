"""Rasterize neutral and smile mouth textures without relying on Blender bake UV state."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np


arguments = sys.argv[sys.argv.index("--") + 1:]
source, target = map(Path, arguments[:2])
bold_smile = "--bold-smile" in arguments[2:]
balanced_smile = "--balanced-smile" in arguments[2:]
surface_facing_smile = "--surface-facing-smile" in arguments[2:]
side_corner = "--side-corner" in arguments[2:]
assert not (bold_smile and balanced_smile)
assert not side_corner or surface_facing_smile
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
panel = bpy.data.objects["WB_FS_mouth_surface_panel_candidate"]
mesh = panel.data
old_uv = mesh.uv_layers.active
old_uv_name = old_uv.name
material = mesh.materials[0]
source_image = material.node_tree.nodes["Image Texture"].image
source_pixels = np.empty(len(source_image.pixels), dtype=np.float32)
source_image.pixels.foreach_get(source_pixels)
source_pixels = source_pixels.reshape(source_image.size[1], source_image.size[0], 4)
bpy.ops.object.select_all(action="DESELECT")
panel.select_set(True)
bpy.context.view_layer.objects.active = panel
atlas = mesh.uv_layers.new(name="Mouth panel atlas")
mesh.uv_layers.active_index = len(mesh.uv_layers) - 1
atlas.active_render = True
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=.015)
bpy.ops.object.mode_set(mode="OBJECT")
old_uv = mesh.uv_layers[old_uv_name]
atlas = mesh.uv_layers["Mouth panel atlas"]

size = 1024
neutral = np.zeros((size, size, 4), dtype=np.float32)
smile = np.zeros_like(neutral)
occupied = np.zeros((size, size), dtype=bool)
clamp = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)
for face in mesh.polygons:
    assert len(face.vertices) == 3
    loops = list(face.loop_indices)
    uv = np.array([atlas.data[i].uv[:] for i in loops])
    original = np.array([old_uv.data[i].uv[:] for i in loops])
    xyz = np.array([mesh.vertices[i].co[:] for i in face.vertices])
    normals = np.array([mesh.vertices[i].normal[:] for i in face.vertices])
    low = np.maximum(np.floor(uv.min(axis=0) * size).astype(int), 0)
    high = np.minimum(np.ceil(uv.max(axis=0) * size).astype(int), size - 1)
    px, py = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
    points = np.stack(((px + .5) / size, (py + .5) / size), axis=-1)
    a, b, c = uv
    denominator = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    assert abs(denominator) > 1e-10
    w0 = ((b[1] - c[1]) * (points[..., 0] - c[0]) + (c[0] - b[0]) * (points[..., 1] - c[1])) / denominator
    w1 = ((c[1] - a[1]) * (points[..., 0] - c[0]) + (a[0] - c[0]) * (points[..., 1] - c[1])) / denominator
    w2 = 1 - w0 - w1
    inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
    x, y = px[inside], py[inside]
    if not len(x):
        continue
    assert not occupied[y, x].any(), face.index
    occupied[y, x] = True
    weights = np.stack((w0[inside], w1[inside], w2[inside]), axis=-1)
    original_uv = np.clip(weights @ original, 0, 1)
    sample = original_uv * np.array([source_image.size[0], source_image.size[1]]) - .5
    x0 = np.floor(sample[:, 0]).astype(int)
    y0 = np.floor(sample[:, 1]).astype(int)
    fx = (sample[:, 0] - x0)[:, None]
    fy = (sample[:, 1] - y0)[:, None]
    x0 = np.clip(x0, 0, source_image.size[0] - 1)
    y0 = np.clip(y0, 0, source_image.size[1] - 1)
    x1 = np.clip(x0 + 1, 0, source_image.size[0] - 1)
    y1 = np.clip(y0 + 1, 0, source_image.size[1] - 1)
    skin = ((1 - fy) * ((1 - fx) * source_pixels[y0, x0] + fx * source_pixels[y0, x1]) +
            fy * ((1 - fx) * source_pixels[y1, x0] + fx * source_pixels[y1, x1]))
    neutral[y, x] = skin
    position = weights @ xyz
    u = (position[:, 1] + .080) / .025
    curve = .085 + (.012 if bold_smile else .0095 if balanced_smile else .008) * u * u
    mask = (1 - clamp(np.abs(position[:, 2] - curve),
                      .0025 if bold_smile else .0020 if balanced_smile else .0012,
                      .0050 if bold_smile else .0040 if balanced_smile else .0032))
    mask *= (1 - clamp(u * u, .65, 1.1)) * clamp(position[:, 0], .345, .375)
    if balanced_smile:
        mask *= 1 - clamp(position[:, 0], .395, .405)
    if surface_facing_smile:
        # The side-facing cheek must not become a dark patch at profile yaw.
        interpolated_normals = weights @ normals
        interpolated_normals /= np.maximum(
            np.linalg.norm(interpolated_normals, axis=1)[:, None], 1e-8
        )
        mask *= clamp(interpolated_normals[:, 0], .62, .88)
    if side_corner:
        # Continue the raised mouth corner on the muzzle's actual side surface.
        # The front-facing smile above fades here, avoiding a projected patch.
        side = np.abs(u)
        corner_height = .086 + .014 * np.minimum(side, 1.65) ** 2
        corner = 1 - clamp(np.abs(position[:, 2] - corner_height), .0015, .0045)
        corner *= clamp(side, .85, 1.2) * (1 - clamp(side, 1.65, 2.2))
        corner *= clamp(position[:, 0], .330, .355)
        corner *= 1 - clamp(interpolated_normals[:, 0], .78, .98)
        mask = np.maximum(mask, corner * .82)
    smile[y, x] = skin * (1 - mask[:, None]) + np.array([.115, .062, .047, 1]) * mask[:, None]

# Expand edge pixels into the 15 px island margin for filtered texture sampling.
for _ in range(12):
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near = np.roll(occupied, (dy, dx), axis=(0, 1))
        fill = ~occupied & near
        if dy > 0: fill[:dy] = False
        if dy < 0: fill[dy:] = False
        if dx > 0: fill[:, :dx] = False
        if dx < 0: fill[:, dx:] = False
        neutral[fill] = np.roll(neutral, (dy, dx), axis=(0, 1))[fill]
        smile[fill] = np.roll(smile, (dy, dx), axis=(0, 1))[fill]
        occupied[fill] = True


def save(name, pixels):
    image = bpy.data.images.new(name, width=size, height=size, alpha=True)
    image.pixels.foreach_set(pixels.ravel())
    image.filepath_raw = str(target.with_name(name + ".png").resolve())
    image.file_format = "PNG"
    image.save()
    filepath = image.filepath_raw
    bpy.data.images.remove(image)
    packed = bpy.data.images.load(filepath, check_existing=False)
    packed.name = name
    packed.pack()
    return packed


neutral_image = save("mouth-panel-neutral-atlas-v2", neutral)
smile_image = save("mouth-panel-smile-atlas-v2", smile)
nodes, links = material.node_tree.nodes, material.node_tree.links
roughness = nodes["Principled BSDF"].inputs["Roughness"].default_value
nodes.clear()
texture = nodes.new("ShaderNodeTexImage")
texture.image = smile_image
principled = nodes.new("ShaderNodeBsdfPrincipled")
principled.inputs["Roughness"].default_value = roughness
output = nodes.new("ShaderNodeOutputMaterial")
links.new(texture.outputs["Color"], principled.inputs["Base Color"])
links.new(principled.outputs["BSDF"], output.inputs["Surface"])
mesh.uv_layers.active_index = len(mesh.uv_layers) - 1
atlas.active_render = True
target.parent.mkdir(parents=True, exist_ok=True)
target.with_suffix(".json").write_text(json.dumps({
    "source": str(source), "atlas_uv": atlas.name,
    "neutral_texture": neutral_image.filepath_raw,
    "smile_texture": smile_image.filepath_raw,
    "panel_faces": len(mesh.polygons),
    "smile_profile": "side_corner_review" if side_corner else
                     "surface_facing_bold_review" if surface_facing_smile and bold_smile else
                     "surface_facing_review" if surface_facing_smile else
                     "bold_review" if bold_smile else
                     "balanced_review" if balanced_smile else "original",
}, indent=2) + "\n")
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
