"""Apply the GreetBow chest edge and UV repair to the production split-face rig.

This preserves the face atlas/material required by the runtime eye swap. It
changes only three existing body vertices and seven body UV triangles.
"""
import json
import sys
from pathlib import Path

import bpy

source, target = map(Path, sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects['WB_FS_v1.0_continuous_mobile_probe']
original = bpy.data.objects['WB_FS_original_face_normal_source']
face = bpy.data.objects['WB_FS_continuous_face_panel']
assert len(body.data.polygons) + len(face.data.polygons) == 14958
assert len(body.data.shape_keys.key_blocks) == len(original.data.shape_keys.key_blocks) == 2

source_positions = [tuple(vertex.co) for vertex in original.data.vertices]
source_faces = {}
for polygon in original.data.polygons:
    signature = tuple(sorted(source_positions[index] for index in polygon.vertices))
    assert signature not in source_faces
    source_faces[signature] = polygon.index
uv_faces = {935, 936, 2622, 2623, 9979, 9988, 10493}
matched_faces = set()
for polygon in body.data.polygons:
    signature = tuple(sorted(tuple(body.data.vertices[index].co)
                             for index in polygon.vertices))
    source_index = source_faces[signature]
    if source_index not in uv_faces:
        continue
    matched_faces.add(source_index)
    for loop_index in polygon.loop_indices:
        body.data.uv_layers.active.data[loop_index].uv = (.8052, .5058)
assert matched_faces == uv_faces, (matched_faces, uv_faces)

moves = {2567: .025, 2613: .025, 2631: .012}
source_by_position = {source_positions[index]: delta for index, delta in moves.items()}
matched_vertices = []
for vertex in body.data.vertices:
    delta = source_by_position.get(tuple(vertex.co))
    if delta is None:
        continue
    matched_vertices.append(vertex.index)
    for key in body.data.shape_keys.key_blocks:
        key.data[vertex.index].co.y += delta
for index, delta in moves.items():
    for key in original.data.shape_keys.key_blocks:
        key.data[index].co.y += delta
assert len(matched_vertices) == len(moves), matched_vertices

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(target.resolve()))
report = {
    'source': str(source), 'target': str(target),
    'body_triangles': len(body.data.polygons),
    'face_triangles': len(face.data.polygons),
    'moved_original_vertices': moves,
    'moved_body_vertices': matched_vertices,
    'recolored_source_faces': sorted(matched_faces),
    'face_material': face.data.materials[0].name,
    'status': 'debug_visual_review_required',
}
target.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n')
print('GREET_CHEST_SPLIT_FACE', json.dumps(report))
