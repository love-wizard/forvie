"""Probe a tapered, same-side shoulder weight field on a run pose source.

blender -b --python-exit-code 1 --python repair_shoulder_weight_field_probe.py -- \
    POSED_SOURCE.blend DEFORMATION_AUDIT.json OUTPUT.blend
"""

import json
import math
import sys
from collections import deque
from pathlib import Path

import bpy


arguments = sys.argv[sys.argv.index("--") + 1:]
source, audit_path, output = map(Path, arguments[:3])
strength = next((float(arg.split("=", 1)[1]) for arg in arguments[3:]
                 if arg.startswith("--strength=")), 1.0)
assert 0 < strength <= 1
audit = json.loads(audit_path.read_text())
assert audit["source"] == str(source)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects[audit["mesh"]]
arm = bpy.data.objects[audit["armature"]]
assert len(arm.data.bones) == 31

neighbors = [set() for _ in body.data.vertices]
for edge in body.data.edges:
    a, b = edge.vertices
    neighbors[a].add(b)
    neighbors[b].add(a)


def eligible(index, side):
    p = body.data.vertices[index].co
    return (0.08 < p.x < 0.34 and -0.27 < p.z < -0.025
            and (p.y > 0.045 if side == "l" else p.y < -0.045))


def vertex_weights(index):
    return {body.vertex_groups[item.group].name: item.weight
            for item in body.data.vertices[index].groups if item.weight > 0}


original = [vertex_weights(i) for i in range(len(body.data.vertices))]
change_report = {}
for side in ("l", "r"):
    seeds = set()
    for edge in audit["worst_edges"]:
        mid = edge["rest_midpoint"]
        if (0.15 < mid[0] < 0.30 and -0.19 < mid[2] < -0.06
                and (mid[1] > 0.055 if side == "l" else mid[1] < -0.055)):
            seeds.update(i for i in edge["vertices"] if eligible(i, side))
    assert seeds, side
    distance = dict.fromkeys(seeds, 0)
    queue = deque(seeds)
    while queue:
        index = queue.popleft()
        if distance[index] >= 10:
            continue
        for adjacent in neighbors[index]:
            if adjacent not in distance and eligible(adjacent, side):
                distance[adjacent] = distance[index] + 1
                queue.append(adjacent)

    bones = ("chest", f"front_{side}_upper", f"front_{side}_lower")
    current = {i: {bone: original[i].get(bone, 0.0) for bone in bones}
               for i in distance}
    for _ in range(12):
        updated = {}
        for index, weights in current.items():
            adjacent = [i for i in neighbors[index] if eligible(i, side)]
            if not adjacent:
                updated[index] = weights
                continue
            alpha = strength * 0.42 * (1 + math.cos(math.pi * distance[index] / 10)) / 2
            target_total = sum(weights.values())
            smoothed = {}
            for bone in bones:
                mean = sum(current.get(i, original[i]).get(bone, 0) for i in adjacent) / len(adjacent)
                smoothed[bone] = (1 - alpha) * weights[bone] + alpha * mean
            total = sum(smoothed.values())
            updated[index] = ({bone: weight * target_total / total
                               for bone, weight in smoothed.items()}
                              if total > 1e-8 else weights)
        current = updated

    for index, weights in current.items():
        for bone, weight in weights.items():
            group = body.vertex_groups[bone]
            if weight > 1e-5:
                group.add([index], weight, "REPLACE")
            else:
                group.remove([index])
    change_report[side] = {"seeds": len(seeds), "region_vertices": len(distance),
                           "max_ring": max(distance.values())}

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
report = {"source": str(source), "audit": str(audit_path),
          "strength": strength,
          "bones": len(arm.data.bones), "triangles": len(body.data.polygons),
          "changed_regions": change_report, "status": "visual_review_required"}
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("SHOULDER_WEIGHT_PROBE " + json.dumps(report))
