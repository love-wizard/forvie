"""Preserve the raw Tide 02 TRELLIS.2 mesh as a packed Blender source.

Usage: blender -b --factory-startup --python script/prepare-tide02-trellis-source.py
"""

import json
import os
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[1]
PREFIX = os.environ.get("TIDE02_SOURCE_PREFIX", "trellis2-tide-spirit-v1")
SOURCE = ROOT / "art/tide02/candidates" / f"{PREFIX}.glb"
TARGET_NAME = "trellis2-tide-spirit-source-v1.blend" if PREFIX == "trellis2-tide-spirit-v1" else f"{PREFIX}-source.blend"
TARGET = ROOT / "art/tide02/candidates" / TARGET_NAME

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes = [obj for obj in bpy.data.objects if obj.type == "MESH"
          and not any(coll.name == "glTF_not_exported" for coll in obj.users_collection)]
if len(meshes) != 1:
    raise RuntimeError(f"Expected one imported mesh, found {len(meshes)}")
body = meshes[0]
body.name = "WB_TD_v1.0_body_tide_TRELLIS_source" if PREFIX == "trellis2-tide-spirit-v1" else f"WB_TD_{PREFIX}_body_TRELLIS_source"
body.data.name = body.name + "_mesh"
for image in bpy.data.images:
    if image.source == "FILE":
        image.pack()

references = [
    ("tide-spirit-turnaround-concept-v1.png", "APPROVED Tide 02 turnaround 2026-11-29"),
    ("tide-spirit-style-aligned-three-quarter-v2-candidate.png", "APPROVED Tide 02 series style 2026-11-30"),
]
for filename, name in references:
    reference = bpy.data.images.load(
        str(ROOT / "art/tide02/references" / filename), check_existing=True
    )
    reference.name = name
    reference.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(TARGET))

report = {
    "source": str(SOURCE.relative_to(ROOT)),
    "body": body.name,
    "triangles": sum(len(face.vertices) - 2 for face in body.data.polygons),
    "uv_layers": len(body.data.uv_layers),
    "materials": len(body.data.materials),
    "packed_images": [image.name for image in bpy.data.images if image.packed_file],
    "bones": 0,
    "status": "authoring_source_unrigged",
}
TARGET.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("TIDE02_SOURCE_RESULT " + json.dumps(report))
