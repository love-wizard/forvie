"""Create a 15k continuous Tide 02 shape probe using Forest 01's voxel method.

The packed high-resolution TRELLIS.2 source stays intact inside the blend.
This is a clay topology probe only: UV, color, eye controls and skin weights
must be authored and visually accepted before mobile export.
"""

import json
import os
from pathlib import Path

import bmesh
import bpy


ROOT = Path(__file__).resolve().parents[1]
STYLE_V2 = os.environ.get("TIDE02_STYLE_V2") == "1"
SOURCE = ROOT / "art/tide02/candidates" / (
    "trellis2-tide-spirit-style-aligned-v2-source.blend" if STYLE_V2
    else "trellis2-tide-spirit-source-v1.blend"
)
TARGET = ROOT / "art/tide02/candidates" / (
    "trellis2-tide-spirit-style-aligned-v2-continuous-lod.blend" if STYLE_V2
    else "trellis2-tide-spirit-continuous-lod-v1.blend"
)
GLB = TARGET.with_suffix(".glb")

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.preferences.filepaths.save_version = 0
original = next(obj for obj in bpy.data.objects if obj.type == "MESH")
candidate = original.copy()
candidate.data = original.data.copy()
candidate.name = "WB_TD_v2_continuous_mobile_probe" if STYLE_V2 else "WB_TD_v1.0_continuous_mobile_probe"
bpy.context.scene.collection.objects.link(candidate)
original.hide_render = True
original.hide_set(True)
bpy.ops.object.select_all(action="DESELECT")
candidate.select_set(True)
bpy.context.view_layer.objects.active = candidate

candidate.data.remesh_voxel_size = 0.004
bpy.ops.object.voxel_remesh()
before = sum(len(face.vertices) - 2 for face in candidate.data.polygons)
modifier = candidate.modifiers.new("Mobile shape probe | 15k", "DECIMATE")
modifier.ratio = min(1.0, 15000 / before)
modifier.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=modifier.name)

candidate.data.materials.clear()
clay = bpy.data.materials.new("WB_TD_v1.0_clay_probe")
clay.diffuse_color = (0.64, 0.68, 0.70, 1)
candidate.data.materials.append(clay)

bm = bmesh.new()
bm.from_mesh(candidate.data)
remaining = set(bm.verts)
components = []
while remaining:
    stack = [remaining.pop()]
    size = 0
    while stack:
        vert = stack.pop()
        size += 1
        for edge in vert.link_edges:
            other = edge.other_vert(vert)
            if other in remaining:
                remaining.remove(other)
                stack.append(other)
    components.append(size)
report = {
    "source": str(SOURCE.relative_to(ROOT)),
    "voxel_size": 0.004,
    "voxel_triangles": before,
    "triangles": sum(len(face.vertices) - 2 for face in candidate.data.polygons),
    "vertices": len(candidate.data.vertices),
    "components": len(components),
    "largest_component_fraction": max(components, default=0) / max(len(bm.verts), 1),
    "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
    "uv_layers": len(candidate.data.uv_layers),
    "source_preserved": original.name in bpy.data.objects,
    "bones": 0,
    "status": "visual_probe_only_rejected" if STYLE_V2 else "visual_probe_only",
}
bm.free()
bpy.ops.wm.save_as_mainfile(filepath=str(TARGET))
bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", use_visible=True)
TARGET.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("TIDE02_CONTINUOUS_LOD " + json.dumps(report))
