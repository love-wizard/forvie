"""Locate conservative edge-collapse candidates away from the face."""

import bpy
import bmesh

body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
bm = bmesh.new()
bm.from_mesh(body.data)
uv_layer = bm.loops.layers.uv.active
rows = []
for edge in bm.edges:
    if any(vertex.co.x >= -.12 or vertex.co.z >= .15 for vertex in edge.verts):
        continue
    if len(edge.link_faces) != 2:
        continue
    faces = {face for vertex in edge.verts for face in vertex.link_faces}
    if len({face.material_index for face in faces}) != 1:
        continue
    uvs = {vertex: [loop[uv_layer].uv.copy() for face in vertex.link_faces
                    for loop in face.loops if loop.vert == vertex]
           for vertex in edge.verts}
    if any(any((uv - values[0]).length > .0001 for uv in values[1:])
           for values in uvs.values()):
        continue
    spread = max(face.normal.angle(other.normal) for face in faces for other in faces)
    rows.append((edge.calc_length(), spread, edge.index,
                 tuple(tuple(round(float(c), 4) for c in vertex.co) for vertex in edge.verts)))
rows.sort(key=lambda row: row[0] * (1 + row[1] * 5))
print("BUDGET_EDGE_COUNT", len(rows))
for length, spread, index, points in rows[:50]:
    print("BUDGET_EDGE", index, round(length, 6), round(spread, 5), points)
bm.free()
