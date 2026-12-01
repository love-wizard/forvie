"""Report face vertices moved by an ear flick, including the unprotected ear seam."""

import json
import sys
from pathlib import Path

import bpy


source, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects["WB_FS_TRELLIS_deformation_probe"]
mesh = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
arm.animation_data.action = bpy.data.actions["WB_FS_v1.0_EarFlick"]


def positions(frame):
    scene.frame_set(frame)
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = evaluated.to_mesh()
    result = [vertex.co.copy() for vertex in data.vertices]
    evaluated.to_mesh_clear()
    return result


rest = positions(1)
frames = {}
outer_ear = [vertex.index for vertex in mesh.data.vertices
             if 0.07 <= vertex.co.x <= 0.15
             and -0.22 <= vertex.co.y <= -0.17
             and 0.35 <= vertex.co.z <= 0.43]
assert outer_ear
outer_ear_displacement = {}
for frame in range(2, 62):
    current = positions(frame)
    outer_ear_displacement[str(frame)] = round(max(
        (current[index] - rest[index]).length for index in outer_ear
    ), 6)
    moved = []
    for vertex, start, now in zip(mesh.data.vertices, rest, current):
        x, y, z = vertex.co
        if not (-0.43 < x < 0.43 and -0.3 < y < 0.05 and 0.03 < z < 0.47):
            continue
        distance = (now - start).length
        if distance > 0.0005:
            moved.append((vertex.index, x, y, z, distance))
    frames[str(frame)] = sorted(moved, key=lambda item: item[-1], reverse=True)[:40]

output.write_text(json.dumps({"top_moved_vertices": frames,
                              "outer_right_ear_displacement_m": outer_ear_displacement},
                             indent=2) + "\n")
print("AUDIT_EAR_FACE_MOTION " + json.dumps({
    "peak_frame": max(frames, key=lambda key: frames[key][0][-1] if frames[key] else 0),
    "outer_right_ear_peak_m": max(outer_ear_displacement.values()),
    "output": str(output),
}))
