"""Audit every rendered mesh vertex against the floor through a Blender action.

Usage: blender -b --python-exit-code 1 --python script/audit-pet-floor-clearance.py -- \
       candidate.blend MESH_NAME FIRST LAST FLOOR_Z REPORT.json [BASELINE_FRAME]
The source's existing below-floor vertices are tolerated per vertex; new
penetration above 3 mm fails the gate.
"""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pet_floor_clearance import frame_clearance


arguments = sys.argv[sys.argv.index("--") + 1:]
source, mesh_name = Path(arguments[0]), arguments[1]
first, last = int(arguments[2]), int(arguments[3])
floor_z, report_path = float(arguments[4]), Path(arguments[5])
baseline_frame = int(arguments[6]) if len(arguments) > 6 else first
assert first <= last and first <= baseline_frame <= last
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
mesh_object = bpy.data.objects[mesh_name]
assert mesh_object.type == "MESH"


def world_vertex_z():
    evaluated = mesh_object.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return [(evaluated.matrix_world @ vertex.co).z for vertex in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


scene.frame_set(baseline_frame)
baseline = world_vertex_z()
samples = {}
worst_frame = None
max_excess = 0.0
for frame in range(first, last + 1):
    scene.frame_set(frame)
    sample = frame_clearance(baseline, world_vertex_z(), floor_z)
    samples[str(frame)] = sample
    if sample["worst_new_penetration_m"] > max_excess:
        max_excess = sample["worst_new_penetration_m"]
        worst_frame = frame

report = {
    "source": str(source), "mesh": mesh_name, "frames": [first, last],
    "baseline_frame": baseline_frame, "floor_z_m": floor_z,
    "max_new_penetration_m": max_excess, "worst_frame": worst_frame,
    "status": "pass" if max_excess <= 0.003 else "fail",
    "samples": samples,
}
if worst_frame is not None:
    worst_index = samples[str(worst_frame)]["worst_vertex"]
    report["worst_vertex_influences"] = sorted(
        ({"bone": mesh_object.vertex_groups[item.group].name,
          "weight": item.weight}
         for item in mesh_object.data.vertices[worst_index].groups),
        key=lambda item: item["weight"], reverse=True,
    )
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, indent=2) + "\n")
print("PET_FLOOR_CLEARANCE " + json.dumps({
    "status": report["status"], "max_new_penetration_m": max_excess,
    "worst_frame": worst_frame,
}))
if report["status"] != "pass":
    raise SystemExit(2)
