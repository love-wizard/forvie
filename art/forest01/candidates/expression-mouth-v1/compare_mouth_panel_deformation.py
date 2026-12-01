"""Verify that extracting the mouth panel preserves the source rig motion."""

import json
import sys
from pathlib import Path

import bpy


source_path, candidate_path, output_path = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
frames = (1, 61, 121, 181, 241)
names = (
    "WB_FS_v1.0_continuous_mobile_probe",
    "WB_FS_continuous_face_panel",
    "WB_FS_mouth_surface_panel_candidate",
)


def polygon_signature(obj, polygon):
    return tuple(sorted(tuple(obj.data.vertices[index].co) for index in polygon.vertices))


def evaluated_positions(obj, frame):
    bpy.context.scene.frame_set(frame)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    positions = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    evaluated.to_mesh_clear()
    return positions


bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
source_lookup = {}
source_positions = {}
source_vertices = {}
for name in names[:2]:
    obj = bpy.data.objects[name]
    source_vertices[name] = [tuple(vertex.co) for vertex in obj.data.vertices]
    for polygon in obj.data.polygons:
        signature = polygon_signature(obj, polygon)
        assert signature not in source_lookup, (name, polygon.index)
        source_lookup[signature] = (name, tuple(polygon.vertices))
    source_positions[name] = {frame: evaluated_positions(obj, frame) for frame in frames}

bpy.ops.wm.open_mainfile(filepath=str(candidate_path.resolve()))
matched = set()
per_frame = {str(frame): 0.0 for frame in frames}
per_object = {}
for name in names:
    obj = bpy.data.objects[name]
    mapping = {}
    for polygon in obj.data.polygons:
        signature = polygon_signature(obj, polygon)
        assert signature in source_lookup, (name, polygon.index)
        assert signature not in matched, (name, polygon.index)
        matched.add(signature)
        source_name, source_indices = source_lookup[signature]
        # Signature gives the source mesh, but its vertex coordinates were
        # captured before opening the candidate file.
        for index in polygon.vertices:
            coordinate = tuple(obj.data.vertices[index].co)
            source_index = next(i for i in source_indices
                                if source_vertices[source_name][i] == coordinate)
            assert index not in mapping or mapping[index] == (source_name, source_index)
            mapping[index] = (source_name, source_index)
    object_error = 0.0
    for frame in frames:
        candidate_positions = evaluated_positions(obj, frame)
        error = max(((candidate_positions[index] - source_positions[source_name][frame][source_index]).length
                     for index, (source_name, source_index) in mapping.items()), default=0.0)
        per_frame[str(frame)] = max(per_frame[str(frame)], error)
        object_error = max(object_error, error)
    per_object[name] = round(object_error, 8)

max_error = max(per_frame.values())
report = {
    "frames": frames,
    "matched_triangles": len(matched),
    "max_world_position_error_m": round(max_error, 8),
    "per_frame_error_m": {frame: round(error, 8) for frame, error in per_frame.items()},
    "per_object_error_m": per_object,
    "status": "deformation_parity_pass" if max_error < 0.0001 else "deformation_parity_fail",
}
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_text(json.dumps(report, indent=2) + "\n")
assert len(matched) == 14_958 and max_error < 0.0001, report
print("COMPARE_MOUTH_PANEL_DEFORMATION " + json.dumps(report))
