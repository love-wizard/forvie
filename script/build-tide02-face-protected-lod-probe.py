"""Evaluate whether protecting the face preserves Tide 02 under decimation.

The candidate is strictly a topology/likeness probe, never a rigged asset.
"""

import json
from pathlib import Path

import bmesh
import bpy


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/tide02/candidates/trellis2-tide-spirit-style-aligned-v2-source.blend"
TARGET = ROOT / "art/tide02/candidates/trellis2-tide-spirit-style-aligned-v2-face-protected-lod.blend"
GLB = TARGET.with_suffix(".glb")
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.preferences.filepaths.save_version = 0
original = next(obj for obj in bpy.data.objects if obj.type == "MESH")
candidate = original.copy()
candidate.data = original.data.copy()
candidate.name = "WB_TD_v2_face_protected_lod_probe"
bpy.context.scene.collection.objects.link(candidate)
original.hide_render = True
original.hide_set(True)

bm = bmesh.new()
bm.from_mesh(candidate.data)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
bm.to_mesh(candidate.data)
bm.free()
candidate.data.update()
face_indices = [vertex.index for vertex in candidate.data.vertices
                if vertex.co.y < -0.34 and vertex.co.z > 0.13
                and abs(vertex.co.x) < 0.23]
group = candidate.vertex_groups.new(name="Preserve face and eye sockets")
group.add(face_indices, 1.0, "REPLACE")
bpy.ops.object.select_all(action="DESELECT")
candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate
before = sum(len(poly.vertices) - 2 for poly in candidate.data.polygons)
modifier = candidate.modifiers.new("30k protect face", "DECIMATE")
modifier.ratio = min(1.0, 30000 / before)
modifier.vertex_group = group.name
modifier.vertex_group_factor = 0.01
modifier.invert_vertex_group = True
modifier.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=modifier.name)
candidate.data.materials.clear()
clay = bpy.data.materials.new("Tide 02 face protected clay")
clay.diffuse_color = (0.47, 0.61, 0.66, 1)
candidate.data.materials.append(clay)
report = {
    "source": str(SOURCE.relative_to(ROOT)),
    "protected_vertices_before": len(face_indices),
    "triangles": sum(len(poly.vertices) - 2 for poly in candidate.data.polygons),
    "vertices": len(candidate.data.vertices),
    "face_vertices_after": sum(vertex.co.y < -0.34 and vertex.co.z > 0.13
                               and abs(vertex.co.x) < 0.23
                               for vertex in candidate.data.vertices),
    "bones": 0,
    "status": "visual_probe_only",
}
bpy.ops.wm.save_as_mainfile(filepath=str(TARGET))
bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", use_visible=True)
TARGET.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("TIDE02_FACE_PROTECTED_LOD " + json.dumps(report))
