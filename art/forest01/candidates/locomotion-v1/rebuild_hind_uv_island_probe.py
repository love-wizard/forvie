"""Reproduce the rejected 14-face hind-fold UV-island replacement.

blender -b --python-exit-code 1 --python rebuild_hind_uv_island_probe.py -- \
  RECESSED_V2.blend OUTPUT.blend

This is a topology diagnostic, not a production repair.
"""

import bpy, bmesh, sys, json, collections
from pathlib import Path

src, out = map(Path, sys.argv[sys.argv.index("--") + 1 :])
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
obj = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
me = obj.data
assert len(me.polygons) == 14722 and len(me.shape_keys.key_blocks) == 2
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
uv = bm.loops.layers.uv.active


def edge_uv(f, e):
    return {l.vert.index: tuple(l[uv].uv) for l in f.loops if l.vert in e.verts}


seed = 14339
seen = {seed}
q = collections.deque([bm.faces[seed]])
while q:
    f = q.popleft()
    for e in f.edges:
        a = edge_uv(f, e)
        for g in e.link_faces:
            if g.index in seen:
                continue
            b = edge_uv(g, e)
            if (
                len(a) == 2
                and len(b) == 2
                and all(max(abs(x - y) for x, y in zip(a[v], b[v])) < 1e-5 for v in a)
            ):
                seen.add(g.index)
                q.append(g)
selected = [bm.faces[i] for i in sorted(seen)]
boundary = {
    e
    for f in selected
    for e in f.edges
    if sum(g.index in seen for g in e.link_faces) == 1
}
uvmap = {
    l.vert: tuple(l[uv].uv)
    for f in selected
    for l in f.loops
    if l.vert in {v for e in boundary for v in e.verts}
}
before = sum(len(e.link_faces) != 2 for e in bm.edges)
assert len(selected) == 14 and len(boundary) == len(uvmap) == 10
print(
    "selected",
    len(selected),
    "boundary",
    len(boundary),
    "uvverts",
    len(uvmap),
    "before_nonmanifold",
    before,
)
bmesh.ops.delete(bm, geom=selected, context="FACES_ONLY")
# Remove only wire edges left by the deleted island. Its boundary edges still have an outer face.
for e in list(bm.edges):
    if len(e.link_faces) == 0:
        bmesh.ops.delete(bm, geom=[e], context="EDGES")
bm.edges.ensure_lookup_table()
remaining = [e for e in boundary if e.is_valid]
print("remaining", len(remaining))
filled = bmesh.ops.holes_fill(bm, edges=remaining, sides=0)["faces"]
assert len(filled) == 1 and len(filled[0].verts) == 10
print("filled", len(filled), [len(f.verts) for f in filled])
tri = bmesh.ops.triangulate(
    bm, faces=filled, quad_method="BEAUTY", ngon_method="BEAUTY"
)["faces"]
print("tri", len(tri))
for f in tri:
    f.material_index = 0
    for l in f.loops:
        l[uv].uv = uvmap[l.vert]
bm.normal_update()
after = sum(len(e.link_faces) != 2 for e in bm.edges)
print(
    "after_nonmanifold",
    after,
    "before_faces",
    len(me.polygons),
    "after_faces",
    len(bm.faces),
    "vertices",
    len(bm.verts),
)
assert after == before
assert after == 60 and len(tri) == 8
bm.to_mesh(me)
bm.free()
me.update()
assert len(me.polygons) == 14716 and len(me.shape_keys.key_blocks) == 2
print(
    "mesh", len(me.vertices), len(me.polygons), "shape", len(me.shape_keys.key_blocks)
)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()))
report = {
    "source": str(src),
    "output": str(out),
    "removed_faces": len(selected),
    "new_faces": len(tri),
    "body_triangles": len(me.polygons),
    "shape_keys": len(me.shape_keys.key_blocks),
    "nonmanifold_edges_before": before,
    "nonmanifold_edges_after": after,
    "status": "visual_rejected_fold_replacement",
}
out.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("HIND_UV_ISLAND_REBUILD " + json.dumps(report))
