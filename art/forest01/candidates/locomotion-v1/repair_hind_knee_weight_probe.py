"""Smooth hind-knee skin weights near audited high-stretch edges.

blender -b --python-exit-code 1 --python repair_hind_knee_weight_probe.py -- \
    SOURCE.blend FRAME18_AUDIT.json OUTPUT.blend [--strength=0.2]

This is a diagnostic weight edit. Run preserve-pet-neutral-after-weights.py
and audit-pet-deformation-series.py before visual review or any promotion.
"""

import json
import math
import sys
from collections import deque
from pathlib import Path

import bpy


args = sys.argv[sys.argv.index("--") + 1:]
source, audit_path, output = map(Path, args[:3])
strength = next((float(arg.split("=", 1)[1]) for arg in args[3:]
                 if arg.startswith("--strength=")), 0.2)
assert 0 < strength <= 1
audit = json.loads(audit_path.read_text())
assert audit["source"] == str(source)
assert audit["pose_frame"] == 18
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects[audit["mesh"]]
assert len([obj for obj in bpy.data.objects if obj.type == "ARMATURE"]) == 1

neighbors = [set() for _ in body.data.vertices]
for edge in body.data.edges:
    a, b = edge.vertices
    neighbors[a].add(b)
    neighbors[b].add(a)


def eligible(index, side):
    point = body.data.vertices[index].co
    return (-0.36 < point.x < -0.13 and -0.29 < point.z < -0.14
            and (point.y > 0.065 if side == "l" else point.y < -0.065))


def weights(index):
    return {body.vertex_groups[item.group].name: item.weight
            for item in body.data.vertices[index].groups if item.weight > 0}


original = [weights(i) for i in range(len(body.data.vertices))]
regions = {}
for side in ("l", "r"):
    seeds = set()
    for edge in audit["worst_edges"]:
        x, y, z = edge["rest_midpoint"]
        if (edge["stretch_ratio"] > 2.5 and -0.33 < x < -0.16
                and -0.25 < z < -0.17
                and (y > 0.07 if side == "l" else y < -0.07)):
            seeds.update(i for i in edge["vertices"] if eligible(i, side))
    assert seeds, side
    distance = dict.fromkeys(seeds, 0)
    queue = deque(seeds)
    while queue:
        index = queue.popleft()
        if distance[index] >= 6:
            continue
        for adjacent in neighbors[index]:
            if adjacent not in distance and eligible(adjacent, side):
                distance[adjacent] = distance[index] + 1
                queue.append(adjacent)

    bones = (f"hind_{side}_upper", f"hind_{side}_lower")
    current = {i: {bone: original[i].get(bone, 0.0) for bone in bones}
               for i in distance}
    for _ in range(8):
        updated = {}
        for index, field in current.items():
            adjacent = [i for i in neighbors[index] if eligible(i, side)]
            if not adjacent:
                updated[index] = field
                continue
            alpha = strength * 0.4 * (1 + math.cos(math.pi * distance[index] / 6)) / 2
            total = sum(field.values())
            smooth = {bone: (1 - alpha) * field[bone] + alpha * sum(
                current.get(i, original[i]).get(bone, 0) for i in adjacent) / len(adjacent)
                      for bone in bones}
            smooth_total = sum(smooth.values())
            updated[index] = ({bone: value * total / smooth_total
                               for bone, value in smooth.items()}
                              if smooth_total > 1e-8 else field)
        current = updated
    for index, field in current.items():
        for bone, value in field.items():
            group = body.vertex_groups[bone]
            if value > 1e-5:
                group.add([index], value, "REPLACE")
            else:
                group.remove([index])
    regions[side] = {"seeds": len(seeds), "region_vertices": len(distance)}

output.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
report = {"source": str(source), "audit": str(audit_path),
          "strength": strength, "regions": regions,
          "status": "neutral_and_full_cycle_review_required"}
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("HIND_KNEE_WEIGHT_PROBE " + json.dumps(report))
