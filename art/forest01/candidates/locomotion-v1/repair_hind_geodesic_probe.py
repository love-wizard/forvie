"""Probe geodesic foreleg-weight transfer from the hind sole.

blender -b --python art/forest01/candidates/locomotion-v1/repair_hind_geodesic_probe.py -- SOURCE.blend OUTPUT.blend
The output is a diagnostic candidate, never an automatically approved mother asset.
"""

import json
import heapq
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
mesh = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
assert len(mesh.parent.data.bones) == 31
original_positions = [tuple(vertex.co) for vertex in mesh.data.vertices]
arm = mesh.parent
arm.animation_data_create()
original_action = arm.animation_data.action
original_frame = bpy.context.scene.frame_current
arm.animation_data.action = None
for bone in arm.pose.bones:
    bone.location = (0, 0, 0)
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = (1, 0, 0, 0)
    bone.scale = (1, 1, 1)


def evaluated_positions():
    bpy.context.view_layer.update()
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    result = [tuple(evaluated.matrix_world @ vertex.co)
              for vertex in evaluated.to_mesh().vertices]
    evaluated.to_mesh_clear()
    return result


def bend_front_legs():
    for side in ("l", "r"):
        bone = arm.pose.bones[f"front_{side}_upper"]
        local_axis = bone.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 1, 0))
        bone.rotation_quaternion = Quaternion(local_axis, math.radians(35))


neutral_before = evaluated_positions()
bend_front_legs()
bent_before = evaluated_positions()
for side in ("l", "r"):
    arm.pose.bones[f"front_{side}_upper"].rotation_quaternion = (1, 0, 0, 0)
changed = 0
transferred = 0.0
changed_indices = []

adjacency = [[] for _ in mesh.data.vertices]
for edge in mesh.data.edges:
    a, b = edge.vertices
    length = math.dist(original_positions[a], original_positions[b])
    adjacency[a].append((b, length))
    adjacency[b].append((a, length))


def geodesic_distances(side):
    seeds = []
    for vertex in mesh.data.vertices:
        weights = {mesh.vertex_groups[item.group].name: item.weight
                   for item in vertex.groups}
        if weights.get(f"hind_{side}_paw", 0) >= 0.6:
            seeds.append(vertex.index)
    distances = [float("inf")] * len(mesh.data.vertices)
    queue = [(0.0, index) for index in seeds]
    heapq.heapify(queue)
    for _, index in queue:
        distances[index] = 0.0
    while queue:
        distance, index = heapq.heappop(queue)
        if distance > distances[index] or distance >= 0.3:
            continue
        for neighbor, length in adjacency[index]:
            candidate = distance + length
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
                heapq.heappush(queue, (candidate, neighbor))
    return distances


side_distance = {side: geodesic_distances(side) for side in ("l", "r")}
for vertex in mesh.data.vertices:
    weights = {mesh.vertex_groups[item.group].name: item.weight
               for item in vertex.groups}
    side = min(("l", "r"), key=lambda name: side_distance[name][vertex.index])
    distance = side_distance[side][vertex.index]
    if distance >= 0.3:
        continue
    hind_names = {name: weight for name, weight in weights.items()
                  if name.startswith(f"hind_{side}_")}
    hind_total = sum(hind_names.values())
    if hind_total < 0.01:
        continue
    front = {name: weight for name, weight in weights.items()
             if name.startswith("front_") and weight > 0}
    leakage = sum(front.values())
    if leakage < 0.0001:
        continue
    distance_t = max(0.0, min(1.0, (0.3 - distance) / 0.28))
    distance_t = distance_t * distance_t * (3 - 2 * distance_t)
    hind_t = max(0.0, min(1.0, hind_total / 0.2))
    hind_t = hind_t * hind_t * (3 - 2 * hind_t)
    transfer_fraction = distance_t * hind_t
    transfer = leakage * transfer_fraction
    if transfer < 1e-7:
        continue
    for name, weight in front.items():
        remaining = weight * (1 - transfer_fraction)
        if remaining < 1e-7:
            mesh.vertex_groups[name].remove([vertex.index])
        else:
            mesh.vertex_groups[name].add([vertex.index], remaining, "REPLACE")
    for name, weight in hind_names.items():
        mesh.vertex_groups[name].add(
            [vertex.index], weight + transfer * weight / hind_total,
            "REPLACE")
    changed += 1
    transferred += transfer
    changed_indices.append(vertex.index)

assert original_positions == [tuple(vertex.co) for vertex in mesh.data.vertices]
remaining_front = max((sum(item.weight for item in mesh.data.vertices[index].groups
                           if mesh.vertex_groups[item.group].name.startswith("front_"))
                       for index in changed_indices), default=0.0)
neutral_after = evaluated_positions()
bend_front_legs()
bent_after = evaluated_positions()
changed_set = set(changed_indices)
neutral_error = max(math.dist(a, b) for a, b in zip(neutral_before, neutral_after))
outside_error = max(math.dist(a, b) for index, (a, b) in enumerate(
    zip(bent_before, bent_after)) if index not in changed_set)
correction = max(math.dist(bent_before[index], bent_after[index])
                 for index in changed_indices) if changed_indices else 0.0
assert neutral_error < 1e-6, neutral_error
assert outside_error < 1e-6, outside_error
for side in ("l", "r"):
    arm.pose.bones[f"front_{side}_upper"].rotation_quaternion = (1, 0, 0, 0)
arm.animation_data.action = original_action
bpy.context.scene.frame_set(original_frame)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
report = {
    "source": str(source), "target": str(target),
    "vertices_changed": changed,
    "front_weight_transferred": round(transferred, 6),
    "changed_indices": changed_indices,
    "rest_positions_unchanged": True,
    "bones": len(mesh.parent.data.bones),
    "body_triangles": sum(len(face.vertices) - 2 for face in mesh.data.polygons),
    "total_triangles": sum(len(face.vertices) - 2 for obj in bpy.data.objects
                           if obj.type == "MESH" and not obj.hide_render
                           for face in obj.data.polygons),
    "remaining_front_weight_on_changed_vertices": round(remaining_front, 9),
    "neutral_max_position_error_m": round(neutral_error, 9),
    "unmodified_vertex_max_bent_error_m": round(outside_error, 9),
    "max_bent_sole_correction_m": round(correction, 6),
    "status": "geodesic_candidate_visual_rejected",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
summary = {key: value for key, value in report.items() if key != "changed_indices"}
print("HIND_SOLE_WEIGHT_REPAIR " + json.dumps(summary))
