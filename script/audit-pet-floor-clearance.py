"""Audit every rendered mesh vertex against the floor through a Blender action.

Usage: blender -b --python-exit-code 1 --python script/audit-pet-floor-clearance.py -- \
       candidate.blend MESH_NAME FIRST LAST FLOOR_Z REPORT.json [BASELINE_FRAME] [FLOOR_PROFILE.json]
The source's existing below-floor vertices are tolerated per vertex; new
penetration above 3 mm fails the gate.
"""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pet_floor_clearance import frame_clearance, verify_floor_z


arguments = sys.argv[sys.argv.index("--") + 1:]
source, mesh_name = Path(arguments[0]), arguments[1]
first, last = int(arguments[2]), int(arguments[3])
floor_z, report_path = float(arguments[4]), Path(arguments[5])
baseline_frame = int(arguments[6]) if len(arguments) > 6 else first
profile_path = Path(arguments[7]) if len(arguments) > 7 else None
assert first <= last and first <= baseline_frame <= last
if profile_path is not None:
    profile_floor_z = json.loads(profile_path.read_text())["floor_z_m"]
    verify_floor_z(floor_z, profile_floor_z)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
mesh_object = bpy.data.objects[mesh_name]
assert mesh_object.type == "MESH"


def world_vertices():
    evaluated = mesh_object.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        return [tuple(evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


scene.frame_set(baseline_frame)
baseline_positions = world_vertices()
baseline = [position[2] for position in baseline_positions]
samples = {}
worst_frame = None
max_excess = 0.0
for frame in range(first, last + 1):
    scene.frame_set(frame)
    sample = frame_clearance(
        baseline, [position[2] for position in world_vertices()], floor_z,
    )
    sample.pop("top_affected_vertices")
    samples[str(frame)] = sample
    if sample["worst_new_penetration_m"] > max_excess:
        max_excess = sample["worst_new_penetration_m"]
        worst_frame = frame

report = {
    "source": str(source), "mesh": mesh_name, "frames": [first, last],
    "baseline_frame": baseline_frame, "floor_z_m": floor_z,
    "floor_profile": str(profile_path) if profile_path else None,
    "max_new_penetration_m": max_excess, "worst_frame": worst_frame,
    "status": "pass" if max_excess <= 0.003 else "fail",
    "samples": samples,
}
if worst_frame is not None:
    worst_index = samples[str(worst_frame)]["worst_vertex"]
    scene.frame_set(worst_frame)
    posed_positions = world_vertices()
    region = frame_clearance(
        baseline, [position[2] for position in posed_positions], floor_z,
        top_limit=len(baseline),
    )
    affected = [item["vertex"] for item in region["top_affected_vertices"]]

    def bounds(positions):
        return {
            axis: [min(positions[index][axis_index] for index in affected),
                   max(positions[index][axis_index] for index in affected)]
            for axis_index, axis in enumerate("xyz")
        }

    dominant_bones = {}
    for index in affected:
        weights = mesh_object.data.vertices[index].groups
        if weights:
            bone = mesh_object.vertex_groups[max(weights, key=lambda item: item.weight).group].name
            dominant_bones[bone] = dominant_bones.get(bone, 0) + 1
    report["worst_region"] = {
        "diagnostic_threshold_m": 0.003,
        "affected_vertex_count": len(affected),
        "top_affected_vertices": region["top_affected_vertices"][:10],
        "baseline_bounds_m": bounds(baseline_positions) if affected else None,
        "posed_bounds_m": bounds(posed_positions) if affected else None,
        "dominant_bone_counts": dict(sorted(dominant_bones.items(), key=lambda item: -item[1])),
    }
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
