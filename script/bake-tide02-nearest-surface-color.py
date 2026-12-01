"""Transfer Tide 02 TRELLIS color to an unrigged continuous mobile probe.

The prior UV-at-vertex transfer tears small facial features after decimation.
This experiment unwraps the low mesh, then samples the nearest point on the
original mesh for every covered atlas texel. It does not repair eye topology.
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


arguments = sys.argv[sys.argv.index("--") + 1:]
source_path, target_path = map(Path, arguments[:2])
size = int(arguments[2]) if len(arguments) >= 3 else 512
bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
high = next(obj for obj in bpy.data.objects
            if obj.type == "MESH" and "TRELLIS_source" in obj.name)
low = bpy.data.objects["WB_TD_v2_continuous_mobile_probe"]

# A fresh non-overlapping atlas is needed because the current transferred UVs
# encode high-mesh seam positions only at the low mesh's sparse vertices.
bpy.ops.object.select_all(action="DESELECT")
low.hide_set(False)
low.select_set(True)
bpy.context.view_layer.objects.active = low
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=0.001, angle_limit=1.5)
bpy.ops.object.mode_set(mode="OBJECT")

high_mesh = high.data
low_mesh = low.data
assert all(len(face.vertices) == 3 for face in high_mesh.polygons)
assert all(len(face.vertices) == 3 for face in low_mesh.polygons)
bvh = BVHTree.FromObject(high, bpy.context.evaluated_depsgraph_get())
high_uv = high_mesh.uv_layers.active.data
low_uv = low_mesh.uv_layers.active.data
source_image = bpy.data.images["Image_0"]
sw, sh = source_image.size
source_pixels = np.empty(sw * sh * 4, dtype=np.float32)
source_image.pixels.foreach_get(source_pixels)
source_pixels = source_pixels.reshape((sh, sw, 4))

atlas = np.zeros((size, size, 4), dtype=np.float32)
covered = np.zeros((size, size), dtype=bool)
sample_distances = []
sample_count = 0
miss_count = 0


def barycentric(point, a, b, c):
    v0, v1, v2 = b - a, c - a, point - a
    d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
    denominator = d00 * d11 - d01 * d01
    if abs(denominator) < 1e-15:
        return None
    d20, d21 = v2.dot(v0), v2.dot(v1)
    beta = (d11 * d20 - d01 * d21) / denominator
    gamma = (d00 * d21 - d01 * d20) / denominator
    return (1 - beta - gamma, beta, gamma)


def sample_image(uv):
    # Blender image.pixels uses a bottom-left origin and stores float RGBA.
    x = min(sw - 1, max(0, int((uv.x % 1.0) * sw)))
    y = min(sh - 1, max(0, int((uv.y % 1.0) * sh)))
    return source_pixels[y, x]


for polygon in low_mesh.polygons:
    loops = list(polygon.loop_indices)
    uv = [low_uv[index].uv.copy() for index in loops]
    xyz = [low_mesh.vertices[low_mesh.loops[index].vertex_index].co.copy() for index in loops]
    min_x = max(0, math.floor(min(item.x for item in uv) * size) - 1)
    max_x = min(size - 1, math.ceil(max(item.x for item in uv) * size) + 1)
    min_y = max(0, math.floor(min(item.y for item in uv) * size) - 1)
    max_y = min(size - 1, math.ceil(max(item.y for item in uv) * size) + 1)
    for y in range(min_y, max_y + 1):
        for x in range(min_x, max_x + 1):
            point = Vector(((x + 0.5) / size, (y + 0.5) / size))
            weights = barycentric(point, *uv)
            if weights is None or min(weights) < -1e-5:
                continue
            point_3d = sum((vertex * weight for vertex, weight in zip(xyz, weights)), Vector())
            nearest, _, face_index, distance = bvh.find_nearest(point_3d)
            if face_index is None:
                miss_count += 1
                continue
            face = high_mesh.polygons[face_index]
            high_xyz = [high_mesh.vertices[index].co for index in face.vertices]
            high_weights = barycentric(nearest, *high_xyz)
            if high_weights is None:
                miss_count += 1
                continue
            source_uv = sum((high_uv[index].uv * weight for index, weight in zip(face.loop_indices, high_weights)), Vector((0, 0)))
            atlas[y, x] = sample_image(source_uv)
            atlas[y, x, 3] = 1
            covered[y, x] = True
            sample_distances.append(distance)
            sample_count += 1

# Fill the eight-pixel UV margin so bilinear texture sampling cannot bleed in
# black space near an island boundary. The atlas still leaves the rest blank.
for _ in range(8):
    new = covered.copy()
    for axis, shift in ((0, 1), (0, -1), (1, 1), (1, -1)):
        shifted_mask = np.roll(covered, shift, axis=axis)
        if axis == 0:
            shifted_mask[0 if shift == 1 else -1] = False
        else:
            shifted_mask[:, 0 if shift == 1 else -1] = False
        fill = shifted_mask & ~new
        shifted_color = np.roll(atlas, shift, axis=axis)
        atlas[fill] = shifted_color[fill]
        new[fill] = True
    covered = new

image = bpy.data.images.new("WB Tide 02 nearest-surface color", size, size, alpha=True)
image.pixels.foreach_set(atlas.ravel())
image.update()
image_path = target_path.with_name(target_path.stem + "-color.png")
image.filepath_raw = str(image_path.resolve())
image.file_format = "PNG"
image.save()
image.pack()
material = bpy.data.materials.new("WB Tide 02 nearest-surface material")
material.use_nodes = True
tree = material.node_tree
texture = tree.nodes.new("ShaderNodeTexImage")
texture.image = image
texture.interpolation = "Linear"
bsdf = tree.nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value = 0.83
tree.links.new(texture.outputs["Color"], bsdf.inputs["Base Color"])
low_mesh.materials.clear()
low_mesh.materials.append(material)
high.hide_render = True
high.hide_set(True)
low.hide_render = False
for polygon in low_mesh.polygons:
    polygon.use_smooth = True

report = {
    "source_triangles": len(high_mesh.polygons),
    "mobile_triangles": len(low_mesh.polygons),
    "bones": 0,
    "atlas_size": size,
    "sampled_texels": sample_count,
    "missed_texels": miss_count,
    "distance_median_m": round(float(np.median(sample_distances)), 6) if sample_distances else None,
    "distance_p95_m": round(float(np.percentile(sample_distances, 95)), 6) if sample_distances else None,
    "image": str(image_path),
    "status": "visual_candidate_only_unrigged",
}
bpy.ops.wm.save_as_mainfile(filepath=str(target_path.resolve()))
target_path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("NEAREST_COLOR " + json.dumps(report))
