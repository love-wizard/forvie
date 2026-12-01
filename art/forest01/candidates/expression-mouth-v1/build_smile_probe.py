"""Probe a topology-preserving smile on the approved Forest Spirit face."""

import json
import math
import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
mesh = body.data
assert [key.name for key in mesh.shape_keys.key_blocks] == ["Basis", "Breathe"]
smile = body.shape_key_add(name="Smile", from_mix=False)
changed = 0
max_displacement = 0.0
for vertex, point in zip(mesh.vertices, smile.data):
    x, y, z = vertex.co
    # The source face looks along +X; its muzzle is centered around Y=-0.10.
    lateral = abs((y + 0.10) / 0.095)
    height = math.exp(-((z - 0.087) / 0.033) ** 2)
    front = min(1.0, max(0.0, (x - 0.305) / 0.07))
    envelope = height * front * max(0.0, 1.0 - lateral ** 3)
    corner = math.exp(-((lateral - 0.68) / 0.26) ** 2)
    cheek = math.exp(-((lateral - 0.60) / 0.40) ** 2)
    dz = envelope * (0.013 * corner + 0.003 * cheek)
    dx = envelope * 0.0025 * cheek
    if dz > 0.0001:
        point.co.z += dz
        point.co.x += dx
        changed += 1
        max_displacement = max(max_displacement, math.hypot(dx, dz))

report = {
    "source": str(source),
    "vertices_changed": changed,
    "max_displacement_m": max_displacement,
    "triangles": sum(len(face.vertices) - 2 for face in mesh.polygons),
    "bones": len(body.parent.data.bones),
    "shape_keys": [key.name for key in mesh.shape_keys.key_blocks],
    "status": "visual_candidate_only",
}
assert report["bones"] == 31
assert report["triangles"] == 14958
assert changed > 0
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("SMILE_PROBE " + json.dumps(report))
