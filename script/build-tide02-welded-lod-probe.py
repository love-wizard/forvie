"""Weld TRELLIS seams before reducing Tide 02 geometry for visual review.

This tests the same seam-cleaning gate used by Forest 01 before skinning.
No mesh is rigged or promoted by this script.
"""

import json
from pathlib import Path

import bmesh
import bpy


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/tide02/candidates/trellis2-tide-spirit-style-aligned-v2-source.blend"
TARGET = ROOT / "art/tide02/candidates/trellis2-tide-spirit-style-aligned-v2-welded-lod-30k.blend"
GLB = TARGET.with_suffix(".glb")
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.preferences.filepaths.save_version = 0
original = next(obj for obj in bpy.data.objects if obj.type == "MESH")
candidate = original.copy()
candidate.data = original.data.copy()
candidate.name = "WB_TD_v2_welded_lod_30k_probe"
bpy.context.scene.collection.objects.link(candidate)
original.hide_render = True
original.hide_set(True)

bm = bmesh.new()
bm.from_mesh(candidate.data)
before_vertices = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
welded_vertices = len(bm.verts)
bm.to_mesh(candidate.data)
bm.free()
candidate.data.update()

bpy.ops.object.select_all(action="DESELECT")
candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate
before_triangles = sum(len(poly.vertices) - 2 for poly in candidate.data.polygons)
modifier = candidate.modifiers.new("30k welded shape probe", "DECIMATE")
modifier.ratio = min(1.0, 30000 / before_triangles)
modifier.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=modifier.name)

candidate.data.materials.clear()
clay = bpy.data.materials.new("Tide 02 welded shape review clay")
clay.diffuse_color = (0.47, 0.61, 0.66, 1)
candidate.data.materials.append(clay)
report = {
    "source": str(SOURCE.relative_to(ROOT)),
    "vertices_before_weld": before_vertices,
    "vertices_after_weld": welded_vertices,
    "triangles": sum(len(poly.vertices) - 2 for poly in candidate.data.polygons),
    "vertices": len(candidate.data.vertices),
    "bones": 0,
    "status": "visual_probe_only",
}
bpy.ops.wm.save_as_mainfile(filepath=str(TARGET))
bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", use_visible=True)
TARGET.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("TIDE02_WELDED_LOD " + json.dumps(report))
