"""Report welded islands of a Tide 02 GLB for accessory cleanup."""

import json
import sys
from pathlib import Path

import bmesh
import bpy


source = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
body = next(obj for obj in bpy.data.objects if obj.type == "MESH")
bm = bmesh.new()
bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
unseen = set(bm.verts)
report = []
while unseen:
    stack = [unseen.pop()]
    members = []
    while stack:
        vertex = stack.pop()
        members.append(vertex)
        for edge in vertex.link_edges:
            neighbor = edge.other_vert(vertex)
            if neighbor in unseen:
                unseen.remove(neighbor)
                stack.append(neighbor)
    center = tuple(sum(v.co[i] for v in members) / len(members) for i in range(3))
    low = tuple(min(v.co[i] for v in members) for i in range(3))
    high = tuple(max(v.co[i] for v in members) for i in range(3))
    report.append({"vertices": len(members), "center": center, "min": low, "max": high})
bm.free()
report.sort(key=lambda item: item["vertices"], reverse=True)
print("TIDE02_COMPONENTS " + json.dumps(report, indent=2))
