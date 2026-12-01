"""Find low-impact backside vertices that could fund a rounded mouth rim."""

import bpy
import bmesh
from mathutils import Vector

body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
bm = bmesh.new()
bm.from_mesh(body.data)
uv_layer = bm.loops.layers.uv.active
rows = []
for vertex in bm.verts:
    if vertex.co.x >= -.15 or len(vertex.link_faces) != 3 or len(vertex.link_edges) != 3:
        continue
    faces = list(vertex.link_faces)
    if any(len(face.verts) != 3 for face in faces):
        continue
    if len({face.material_index for face in faces}) != 1:
        continue
    uvs = [loop[uv_layer].uv.copy() for face in faces for loop in face.loops
           if loop.vert == vertex]
    if any((uv - uvs[0]).length > .0001 for uv in uvs[1:]):
        continue
    normal_spread = max(face.normal.angle(other.normal) for face in faces
                        for other in faces)
    area = sum(face.calc_area() for face in faces)
    rows.append((normal_spread, area, vertex.co.copy(), vertex.index))
rows.sort(key=lambda row: (row[0], row[1]))
print("BUDGET_CANDIDATE_COUNT", len(rows))
for spread, area, point, index in rows[:50]:
    print("BUDGET_VERTEX", index, tuple(round(float(v), 5) for v in point),
          round(float(spread), 5), round(float(area), 8))
bm.free()
