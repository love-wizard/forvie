"""Add one matched cheek Shape Key to the split-face Forest Spirit candidate.

blender -b --python build_happy_cheek_eye_probe.py -- SOURCE.blend TARGET.blend [--profile-puff]
This is an editable facial probe; visual and phone review decide acceptance.
"""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
profile_puff = "--profile-puff" in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
names = (
    "WB_FS_v1.0_continuous_mobile_probe",
    "WB_FS_continuous_face_panel",
    "WB_FS_mouth_surface_panel_candidate",
)
objects = [bpy.data.objects[name] for name in names]
rest = {obj.name: [tuple(vertex.co) for vertex in obj.data.vertices]
        for obj in objects}


def clamp(value):
    return min(1.0, max(0.0, value))


def cheek_offset(co):
    x, y, z = co
    front = clamp((x - .270) / .070)
    lateral = abs((y + .080) / .060)
    mouth_corner = math.exp(-((lateral - .67) / .29) ** 2)
    mouth_height = math.exp(-((z - .088) / .043) ** 2)
    mouth = mouth_corner * mouth_height * front
    lower_eye = sum(
        math.exp(-((y - eye_y) / .035) ** 2)
        for eye_y in (-.110, -.022)
    ) * math.exp(-((z - .135) / .030) ** 2) * front
    profile = (math.exp(-((x - .342) / .032) ** 2)
               * math.exp(-((abs(y + .080) - .043) / .029) ** 2)
               * math.exp(-((z - .108) / .035) ** 2)) if profile_puff else 0
    outward = 1 if y > -.080 else -1
    return (.001 * mouth + .002 * lower_eye + .003 * profile,
            outward * (.008 * mouth + .023 * profile),
            .014 * mouth + .010 * lower_eye + .012 * profile)


changes = {}
max_displacement = 0.0
matching_positions = defaultdict(list)
for obj in objects:
    assert obj.data.shape_keys is not None
    assert "HappyCheek" not in obj.data.shape_keys.key_blocks
    key = obj.shape_key_add(name="HappyCheek", from_mix=False)
    changed = 0
    for vertex, point in zip(obj.data.vertices, key.data):
        dx, dy, dz = cheek_offset(vertex.co)
        distance = math.sqrt(dx * dx + dy * dy + dz * dz)
        if distance > .0001:
            point.co.x += dx
            point.co.y += dy
            point.co.z += dz
            changed += 1
            max_displacement = max(max_displacement, distance)
        matching_positions[tuple(round(component, 6) for component in vertex.co)].append(
            tuple(point.co)
        )
    changes[obj.name] = changed
    assert rest[obj.name] == [tuple(vertex.co) for vertex in obj.data.vertices]

seam_error = max(
    math.dist(points[0], point)
    for points in matching_positions.values() if len(points) > 1
    for point in points[1:]
)
triangles = sum(len(face.vertices) - 2 for obj in objects
                for face in obj.data.polygons)
report = {
    "source": str(source),
    "target": str(target),
    "shape_key": "HappyCheek",
    "vertices_changed": changes,
    "max_displacement_m": round(max_displacement, 6),
    "matching_seam_max_error_m": round(seam_error, 9),
    "rest_positions_unchanged": True,
    "triangles": triangles,
    "bones": len(objects[0].parent.data.bones),
    "status": "visual_candidate_only",
    "profile_puff": profile_puff,
}
assert triangles == 14_958 and report["bones"] == 31
assert changes[names[0]] > 0 and changes[names[2]] > 0
assert seam_error < 1e-5, seam_error
target.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("HAPPY_CHEEK_PROBE " + json.dumps(report))
