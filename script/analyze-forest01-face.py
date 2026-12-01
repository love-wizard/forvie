"""Inspect textured dark facial regions before authoring eye and mouth controls."""

from collections import Counter, defaultdict
from pathlib import Path
import bpy

base = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(base / 'art/forest01/forest01-rig-review.blend'))
mesh = next(obj for obj in bpy.data.objects if obj.type == 'MESH')
albedo = bpy.data.images['Image_0']
width, height = albedo.size
pixels = albedo.pixels[:]
uv_layer = mesh.data.uv_layers.active.data
bins = Counter()
samples = defaultdict(list)
for polygon in mesh.data.polygons:
    center = polygon.center
    x, y, z = center
    if not (-.05 < x < .48 and -.35 < y < .35 and .15 < z < .29):
        continue
    u = sum(uv_layer[index].uv.x for index in polygon.loop_indices) / len(polygon.loop_indices)
    v = sum(uv_layer[index].uv.y for index in polygon.loop_indices) / len(polygon.loop_indices)
    pixel_index = 4 * ((int(v * height) % height) * width + int(u * width) % width)
    color = pixels[pixel_index:pixel_index + 3]
    luminosity = sum(color) / 3
    if luminosity > .03:
        continue
    key = tuple(round(value / .025) * .025 for value in (x, y, z))
    bins[key] += 1
    if len(samples[key]) < 3:
        samples[key].append((tuple(round(value, 3) for value in (x,y,z)), round(luminosity, 3)))
print('DARK_FACE_BINS', bins.most_common(60))
for key, count in bins.most_common(20):
    print('BIN', key, count, samples[key])
