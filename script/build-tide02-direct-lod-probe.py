"""Test source-preserving decimation of Tide 02 before any rigging.

This follows the Forest 01 candidate-comparison gate. The output remains a
visual probe until face, limbs and tail survive four-view inspection.
"""

import json
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/tide02/candidates/trellis2-tide-spirit-style-aligned-v2-source.blend"
TARGET = ROOT / "art/tide02/candidates/trellis2-tide-spirit-style-aligned-v2-direct-lod-30k.blend"
GLB = TARGET.with_suffix(".glb")
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.preferences.filepaths.save_version = 0
original = next(obj for obj in bpy.data.objects if obj.type == "MESH")
candidate = original.copy()
candidate.data = original.data.copy()
candidate.name = "WB_TD_v2_direct_lod_30k_probe"
bpy.context.scene.collection.objects.link(candidate)
original.hide_render = True
original.hide_set(True)
before = sum(len(poly.vertices) - 2 for poly in candidate.data.polygons)
bpy.ops.object.select_all(action="DESELECT")
candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate
modifier = candidate.modifiers.new("30k likeness probe", "DECIMATE")
modifier.ratio = min(1.0, 30000 / before)
modifier.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=modifier.name)
after = sum(len(poly.vertices) - 2 for poly in candidate.data.polygons)
bpy.ops.wm.save_as_mainfile(filepath=str(TARGET))
bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", use_visible=True)
report = {
    "source": str(SOURCE.relative_to(ROOT)),
    "triangles_before": before,
    "triangles_after": after,
    "uv_layers": len(candidate.data.uv_layers),
    "materials": len(candidate.data.materials),
    "bones": 0,
    "status": "visual_probe_only_rejected",
}
TARGET.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("TIDE02_DIRECT_LOD " + json.dumps(report))
