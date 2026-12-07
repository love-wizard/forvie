"""Isolated transfer of hind-leg contamination on distal tail leaves.

blender -b --python-exit-code 1 --python repair_tail_foreign_weights_probe.py -- \
    SOURCE.blend OUTPUT.blend --strength=0.5
"""

import json
import math
import sys
from collections import deque
from pathlib import Path

import bpy


args = sys.argv[sys.argv.index("--") + 1:]
source, output = map(Path, args[:2])
strength = next((float(arg.split("=", 1)[1]) for arg in args[2:]
                 if arg.startswith("--strength=")), 0.5)
ring_count = next((int(arg.split("=", 1)[1]) for arg in args[2:]
                   if arg.startswith("--rings=")), 0)
preserve_neutral = "--preserve-frame1" in args[2:]
assert 0 < strength <= 1
assert 0 <= ring_count <= 8
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
mesh = next(obj for obj in bpy.data.objects
            if obj.type == "MESH" and len(obj.data.vertices) == 7323)
names = {group.index: group.name for group in mesh.vertex_groups}
tail = mesh.vertex_groups["tail_4"]
scene = bpy.context.scene


def evaluated_points(frame):
    scene.frame_set(frame)
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    positions = [evaluated.matrix_world @ vertex.co for vertex in data.vertices]
    evaluated.to_mesh_clear()
    return positions


def deformation_metrics():
    neutral, posed = evaluated_points(1), evaluated_points(9)
    ratios = []
    tail_ratios = []
    for edge in mesh.data.edges:
        a, b = edge.vertices
        length = (neutral[a] - neutral[b]).length
        if length < 0.005:
            continue
        ratio = (posed[a] - posed[b]).length / length
        ratios.append(ratio)
        midpoint = (mesh.data.vertices[a].co + mesh.data.vertices[b].co) * 0.5
        if midpoint.x < -0.28 and midpoint.z < -0.29:
            tail_ratios.append(ratio)
    return {"global_over_2": sum(value > 2 for value in ratios),
            "global_max": round(max(ratios), 5),
            "tail_edges": len(tail_ratios),
            "tail_over_2": sum(value > 2 for value in tail_ratios),
            "tail_max": round(max(tail_ratios), 5)}


before = deformation_metrics()
original_neutral = evaluated_points(1)
weights_by_vertex = [{names[item.group]: item.weight for item in vertex.groups}
                     for vertex in mesh.data.vertices]
seeds = []
for vertex in mesh.data.vertices:
    weights = weights_by_vertex[vertex.index]
    if (weights.get("tail_4", 0) > 0.5
            and any(name.startswith("hind_") and weight > 0.01
                    for name, weight in weights.items())):
        assert vertex.co.x < -0.30 and vertex.co.z < -0.29, vertex.index
        seeds.append(vertex.index)
assert len(seeds) == 21, len(seeds)
neighbors = [set() for _ in mesh.data.vertices]
for edge in mesh.data.edges:
    a, b = edge.vertices
    neighbors[a].add(b)
    neighbors[b].add(a)
distance = dict.fromkeys(seeds, 0)
queue = deque(seeds)
while queue:
    index = queue.popleft()
    if distance[index] >= ring_count:
        continue
    for adjacent in neighbors[index]:
        vertex = mesh.data.vertices[adjacent]
        weights = weights_by_vertex[adjacent]
        if (adjacent not in distance and vertex.co.x < -0.28
                and vertex.co.z < -0.29 and weights.get("tail_4", 0) > 0.2):
            distance[adjacent] = distance[index] + 1
            queue.append(adjacent)
changed = []
for index, rings in distance.items():
    vertex = mesh.data.vertices[index]
    weights = weights_by_vertex[index]
    tail_weight = weights.get("tail_4", 0.0)
    hind = {name: weight for name, weight in weights.items()
            if name.startswith("hind_") and weight > 0.01}
    if not hind:
        continue
    taper = (1 + math.cos(math.pi * rings / (ring_count + 1))) / 2
    factor = strength * taper
    transfer = sum(hind.values()) * factor
    for name, weight in hind.items():
        replacement = weight * (1 - factor)
        if replacement > 1e-5:
            mesh.vertex_groups[name].add([vertex.index], replacement, "REPLACE")
        else:
            mesh.vertex_groups[name].remove([vertex.index])
    tail.add([vertex.index], tail_weight + transfer, "REPLACE")
    changed.append({"vertex": vertex.index, "ring": rings,
                    "transferred_weight": round(transfer, 6)})

assert len(changed) >= 21, len(changed)
changed_indices = [item["vertex"] for item in changed]
neutral_before_correction = evaluated_points(1)
neutral_error_before = max((original_neutral[index] - neutral_before_correction[index]).length
                           for index in changed_indices)
if preserve_neutral:
    assert mesh.data.shape_keys and mesh.data.shape_keys.key_blocks[0].name == "Basis"
    inverse_world = mesh.matrix_world.to_3x3().inverted()
    for _ in range(8):
        current = evaluated_points(1)
        max_error = max((original_neutral[index] - current[index]).length
                        for index in changed_indices)
        if max_error < 0.00001:
            break
        for index in changed_indices:
            correction = inverse_world @ (original_neutral[index] - current[index])
            for key in mesh.data.shape_keys.key_blocks:
                key.data[index].co += correction
        mesh.data.update()
        bpy.context.view_layer.update()
neutral_after_correction = evaluated_points(1)
neutral_error_after = max((original_neutral[index] - neutral_after_correction[index]).length
                          for index in changed_indices)
neutral_all_error_after = max((before_point - after_point).length for before_point, after_point
                              in zip(original_neutral, neutral_after_correction))
after = deformation_metrics()
scene.frame_set(1)
output.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
report = {"source": str(source), "strength": strength, "rings": ring_count,
          "preserve_frame1": preserve_neutral,
          "seed_vertices": seeds,
          "changed_vertices": changed,
          "neutral_max_error_before_m": round(neutral_error_before, 7),
          "neutral_max_error_after_m": round(neutral_error_after, 7),
          "neutral_max_all_error_after_m": round(neutral_all_error_after, 7),
          "deformation_before": before, "deformation_after": after,
          "status": "deformation_and_visual_review_required"}
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("TAIL_FOREIGN_WEIGHT_PROBE " + json.dumps({
    "strength": strength, "rings": ring_count,
    "changed_vertices": len(changed)
}))
