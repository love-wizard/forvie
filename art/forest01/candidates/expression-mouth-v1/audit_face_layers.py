"""List ray intersections through the proposed mouth on a Blender head mesh."""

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
for y in (-0.09, -0.066, -0.04):
    for z in (0.05, 0.065, 0.08):
        origin = Vector((0.6, y, z))
        hits = []
        for _ in range(12):
            point, normal, face_index, _ = surface.ray_cast(origin, Vector((-1, 0, 0)))
            if point is None:
                break
            hits.append((round(point.x, 5), round(normal.x, 3), face_index))
            origin = point + Vector((-0.0002, 0, 0))
        print(f"ray y={y:.3f} z={z:.3f}: {hits}")
bm.free()
