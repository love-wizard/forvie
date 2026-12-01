"""Audit connected front-surface face selections before a mouth cut."""

import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
bm = bmesh.new()
bm.from_mesh(body.data)
surface = BVHTree.FromBMesh(bm)
edges = [edge for edge in bm.edges if (
    lambda p: p.x > 0.26 and abs(p.y + 0.066) < 0.085 and 0.03 < p.z < 0.115
)((edge.verts[0].co + edge.verts[1].co) * 0.5)]
bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)


def components(faces):
    unseen = set(faces)
    output = []
    while unseen:
        pending = [unseen.pop()]
        group = set(pending)
        while pending:
            for edge in pending.pop().edges:
                for neighbor in edge.link_faces:
                    if neighbor in unseen:
                        unseen.remove(neighbor)
                        pending.append(neighbor)
                        group.add(neighbor)
        output.append(group)
    return sorted(output, key=len, reverse=True)


for name, rule in (
    ("x029", lambda p, f, x: p.x > .29),
    ("surface", lambda p, f, x: p.x > .26 and abs(p.x - x) < .008),
    ("normal", lambda p, f, x: p.x > .26 and f.normal.x > .15),
    ("surface_normal", lambda p, f, x: p.x > .26 and abs(p.x - x) < .015 and f.normal.x > .15),
    ("x026", lambda p, f, x: p.x > .26),
):
    chosen = []
    for face in bm.faces:
        center = face.calc_center_median()
        if ((center.y + .066) / .035) ** 2 + ((center.z - .065) / .014) ** 2 >= 1:
            continue
        hit, _, _, _ = surface.ray_cast(Vector((.6, center.y, center.z)), Vector((-1, 0, 0)))
        if hit is not None and rule(center, face, hit.x):
            chosen.append(face)
    groups = components(chosen)
    print(name, "faces", len(chosen), "groups", [len(group) for group in groups],
          "bounds", [
              [(round(min(vertex.co[i] for face in group for vertex in face.verts), 3),
                round(max(vertex.co[i] for face in group for vertex in face.verts), 3))
               for i in range(3)]
              for group in groups[:3]
          ])
