"""Compare split-face atlas deformation to the shipped single-mesh v10 rig."""

import json
import sys
from pathlib import Path

import bpy


shipped, candidate, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
frames = (1, 61, 121, 181, 241)
bpy.ops.wm.open_mainfile(filepath=str(shipped.resolve()))
source = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
positions = [tuple(vertex.co) for vertex in source.data.vertices]
triangles = [tuple(polygon.vertices) for polygon in source.data.polygons]
lookup = {
    tuple(sorted(positions[index] for index in polygon.vertices)): polygon.index
    for polygon in source.data.polygons
}
source_samples = {}
for frame in frames:
    bpy.context.scene.frame_set(frame)
    evaluated = source.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    source_samples[frame] = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    evaluated.to_mesh_clear()

bpy.ops.wm.open_mainfile(filepath=str(candidate.resolve()))
max_error = 0.0
per_frame = {}
matched = set()
for name in ("WB_FS_v1.0_continuous_mobile_probe", "WB_FS_continuous_face_panel"):
    obj = bpy.data.objects[name]
    mapping = {}
    for polygon in obj.data.polygons:
        signature = tuple(sorted(tuple(obj.data.vertices[index].co)
                                 for index in polygon.vertices))
        original_polygon = lookup[signature]
        assert original_polygon not in matched
        matched.add(original_polygon)
        original_by_position = {positions[index]: index for index in triangles[original_polygon]}
        for index in polygon.vertices:
            source_index = original_by_position[tuple(obj.data.vertices[index].co)]
            assert index not in mapping or mapping[index] == source_index
            mapping[index] = source_index
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        error = max((evaluated.matrix_world @ mesh.vertices[index].co
                     - source_samples[frame][source_index]).length
                    for index, source_index in mapping.items())
        per_frame[str(frame)] = max(per_frame.get(str(frame), 0.0), error)
        max_error = max(max_error, error)
        evaluated.to_mesh_clear()

assert len(matched) == 14_958
report = {
    "frames": frames,
    "matched_triangles": len(matched),
    "max_world_position_error_m": round(max_error, 8),
    "per_frame_error_m": {frame: round(value, 8) for frame, value in per_frame.items()},
    "status": "deformation_parity_pass" if max_error < 0.0001 else "deformation_parity_fail",
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2) + "\n")
assert max_error < 0.0001, report
print("COMPARE_FACE_ATLAS_DEFORMATION " + json.dumps(report))
