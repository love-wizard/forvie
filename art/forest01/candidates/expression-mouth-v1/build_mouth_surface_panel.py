"""Duplicate the actually visible mouth patch as a skinned texture-state substrate."""

import json
import sys
from pathlib import Path

import bpy
import bmesh


source, report_path, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
extract = "--extract" in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
source_mesh = body.data
report = json.loads(report_path.read_text())
assert source.name == Path(report["source"]).name
face_ids = set()
for row_index, row in enumerate(report["samples"]):
    z = report["region"]["z_range"][0] + row_index * report["region"]["step_m"]
    for column_index, sample in enumerate(row):
        if not sample or sample["mesh"] != body.name:
            continue
        y = report["region"]["y_range"][0] + column_index * report["region"]["step_m"]
        if ((y + .08) / .05) ** 2 + ((z - .09) / .035) ** 2 > .8 ** 2:
            continue
        face_ids.add(sample["face_index"])

selected = [source_mesh.polygons[index] for index in sorted(face_ids)]
assert 20 <= len(selected) <= 40, len(selected)
vertex_ids = sorted({index for polygon in selected for index in polygon.vertices})
index_map = {old: new for new, old in enumerate(vertex_ids)}
vertices = [source_mesh.vertices[index].co + source_mesh.vertices[index].normal * (0 if extract else .0006)
            for index in vertex_ids]
faces = [[index_map[index] for index in polygon.vertices] for polygon in selected]
panel_mesh = bpy.data.meshes.new("WB mouth surface panel candidate mesh")
panel_mesh.from_pydata(vertices, [], faces)
panel_mesh.update()
original_uv = source_mesh.uv_layers.active.data
panel_uv = panel_mesh.uv_layers.new(name="Original body UV")
for new_face, old_face in zip(panel_mesh.polygons, selected):
    for new_loop, old_loop in zip(new_face.loop_indices, old_face.loop_indices):
        panel_uv.data[new_loop].uv = original_uv[old_loop].uv
        panel_mesh.polygons[new_face.index].use_smooth = old_face.use_smooth
panel_material = source_mesh.materials[0].copy()
panel_material.name = "WB mouth panel neutral candidate"
panel_mesh.materials.append(panel_material)

panel = bpy.data.objects.new("WB_FS_mouth_surface_panel_candidate", panel_mesh)
bpy.context.collection.objects.link(panel)
panel.parent = body.parent
panel.matrix_parent_inverse = body.matrix_parent_inverse.copy()
panel.matrix_world = body.matrix_world.copy()
for group in body.vertex_groups:
    panel.vertex_groups.new(name=group.name)
for old_index, new_index in index_map.items():
    for assignment in source_mesh.vertices[old_index].groups:
        panel.vertex_groups[assignment.group].add([new_index], assignment.weight, "REPLACE")
armature = panel.modifiers.new("Armature", "ARMATURE")
armature.object = body.parent
source_normals = next(modifier for modifier in body.modifiers if modifier.type == "DATA_TRANSFER")
normal_transfer = panel.modifiers.new("Original surface normals", "DATA_TRANSFER")
normal_transfer.object = source_normals.object
normal_transfer.data_types_loops = set(source_normals.data_types_loops)
normal_transfer.loop_mapping = source_normals.loop_mapping
normal_transfer.mix_mode = source_normals.mix_mode
normal_transfer.mix_factor = source_normals.mix_factor

if extract:
    for original_key in source_mesh.shape_keys.key_blocks:
        panel_key = panel.shape_key_add(name=original_key.name, from_mix=False)
        for old_index, new_index in index_map.items():
            panel_key.data[new_index].co = original_key.data[old_index].co
        panel_key.value = original_key.value
    bm = bmesh.new()
    bm.from_mesh(source_mesh)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[index] for index in face_ids], context="FACES")
    bm.to_mesh(source_mesh)
    bm.free()
    source_mesh.update()

body_tris = sum(len(face.vertices) - 2 for face in source_mesh.polygons)
face_panel = bpy.data.objects["WB_FS_continuous_face_panel"]
face_tris = sum(len(face.vertices) - 2 for face in face_panel.data.polygons)
panel_tris = sum(len(face.vertices) - 2 for face in panel_mesh.polygons)
audit = {
    "source": str(source), "extracted": extract, "panel_faces": len(selected),
    "panel_vertices": len(vertex_ids), "panel_triangles": panel_tris,
    "total_triangles": body_tris + face_tris + panel_tris,
    "bones": len(body.parent.data.bones),
    "status": "neutral_visual_candidate_only",
}
assert audit["total_triangles"] <= 15000
print("MOUTH_SURFACE_PANEL_AUDIT " + json.dumps(audit))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
target.with_suffix(".json").write_text(json.dumps(audit, indent=2) + "\n")
