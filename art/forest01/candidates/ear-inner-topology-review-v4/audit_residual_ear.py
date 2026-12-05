"""Map bright fragments in a fixed front render back to visible mesh faces.

Run with Blender after building ear-inner-v4.blend. The ROI and camera match
build_ear_inner_v4.py's front review, so the report identifies the UV islands
that still expose old white paint underneath the projected leaves.
"""

import bpy
import json
import sys
from collections import Counter
from pathlib import Path
from mathutils import Vector


args = sys.argv[sys.argv.index("--") + 1 :]
if len(args) != 3:
    raise SystemExit("usage: blender -b --python audit_residual_ear.py -- CANDIDATE.blend FRONT.png REPORT.json")
blend_path, render_path, report_path = map(Path, args)
bpy.ops.wm.open_mainfile(filepath=str(blend_path.resolve()))
scene = bpy.context.scene
camera = scene.camera
target = Vector((0.26, 0.07, 0.35))
camera.location = target + Vector((0.8, 0, 0.16))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
scene.frame_set(1)
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
direction = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
image = bpy.data.images.load(str(render_path.resolve()), check_existing=False)
width, height = image.size
assert (width, height) == (900, 900), image.size
pixels = image.pixels[:]

# This rectangle encloses the viewer-right ear lining, leaving the forehead
# and cheek outside the audit. Sample every second pixel to keep ray counts low.
region = (430, 455, 565, 655)
bright_by_face = Counter()
all_by_face = Counter()
examples = {}
for py in range(region[1], region[3], 2):
    for px in range(region[0], region[2], 2):
        origin = camera.matrix_world @ Vector(
            ((px / width - 0.5) * camera.data.ortho_scale,
             (0.5 - py / height) * camera.data.ortho_scale, 0)
        )
        hit, point, _, face, obj, _ = scene.ray_cast(depsgraph, origin, direction)
        if not hit or obj != body or face >= 14567:
            continue
        all_by_face[face] += 1
        rgba = pixels[((height - 1 - py) * width + px) * 4 :][:3]
        # Light cream leaf/fragment pixels are brighter and less red than the
        # peach lining; projected leaf faces are excluded above by face ID.
        if min(rgba) < 0.64 or sum(rgba) / 3 < 0.71:
            continue
        bright_by_face[face] += 1
        examples.setdefault(face, [px, py])

uv_layer = body.data.uv_layers.active.data
faces = []
for face, bright_count in bright_by_face.most_common():
    polygon = body.data.polygons[face]
    uv = [uv_layer[index].uv for index in polygon.loop_indices]
    faces.append(
        {"face": face, "bright_samples": bright_count,
         "all_samples": all_by_face[face], "example_pixel": examples[face],
         "uv_center": [sum(p.x for p in uv) / len(uv),
                       sum(p.y for p in uv) / len(uv)]}
    )
report = {
    "source": str(blend_path), "render": str(render_path),
    "region": list(region), "sample_step": 2,
    "bright_body_samples": sum(bright_by_face.values()),
    "affected_body_faces": len(faces), "faces": faces,
}
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, indent=2) + "\n")
print("EAR_RESIDUAL " + json.dumps({key: report[key] for key in
                                    ("bright_body_samples", "affected_body_faces")}))
