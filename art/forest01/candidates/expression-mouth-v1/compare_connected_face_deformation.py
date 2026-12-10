"""Compare all joined face vertices with the three source surfaces across idle frames.

blender -b --python-exit-code 1 --python compare_connected_face_deformation.py --
  SOURCE.blend CONNECTED.blend REPORT.json
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import bpy


source, candidate, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
frames = (1, 61, 121, 181, 241)
names = (
    "WB_FS_v1.0_continuous_mobile_probe",
    "WB_FS_continuous_face_panel",
    "WB_FS_mouth_surface_panel_candidate",
)


def snapshot(path, object_names):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()))
    objects = [bpy.data.objects[name] for name in object_names]
    positions = defaultdict(lambda: defaultdict(list))
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for obj in objects:
            evaluated = obj.evaluated_get(depsgraph)
            mesh = evaluated.to_mesh()
            assert len(mesh.vertices) == len(obj.data.vertices)
            for original, vertex in zip(obj.data.vertices, mesh.vertices):
                key = tuple(round(value, 6) for value in original.co)
                positions[frame][key].append(evaluated.matrix_world @ vertex.co)
            evaluated.to_mesh_clear()
    return positions


before = snapshot(source, names)
after = snapshot(candidate, names[:1])
per_frame = {}
source_seam_error = 0.0
for frame in frames:
    assert before[frame].keys() == after[frame].keys()
    error = 0.0
    for key, points in before[frame].items():
        source_seam_error = max(source_seam_error, *(
            (point - points[0]).length for point in points[1:]), 0.0)
        assert len(after[frame][key]) == 1
        error = max(error, (points[0] - after[frame][key][0]).length)
    per_frame[str(frame)] = error
report = {
    "source": str(source),
    "candidate": str(candidate),
    "frames": frames,
    "matched_unique_vertices": len(before[frames[0]]),
    "max_source_seam_error_m": source_seam_error,
    "per_frame_max_world_error_m": per_frame,
    "max_world_error_m": max(per_frame.values()),
}
assert report["matched_unique_vertices"] == 7323
assert report["max_source_seam_error_m"] < 1e-5
assert report["max_world_error_m"] < 1e-5
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2) + "\n")
print("CONNECTED_FACE_DEFORMATION " + json.dumps(report))
