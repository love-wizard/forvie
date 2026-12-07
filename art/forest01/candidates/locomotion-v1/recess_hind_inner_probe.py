"""Reproduce the rejected inner-shell recess on the v10 geodesic probe.

blender -b --python-exit-code 1 --python recess_hind_inner_probe.py -- \
  GEODESIC.blend OUTPUT.blend --shin-mm 12

Use 35 for the deeper v3 shin probe. This does not produce an approved asset.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy


TOE_FACES = (14391, 14392, 14343, 6849, 6847, 14399, 14394, 6776, 14385,
             14402, 6787, 14328, 6777, 14389, 14344, 14342, 6844, 14187, 11991)
SHIN_FACES = (4579, 14228, 4582, 14229, 14339, 14223, 4581, 14240)


def recess(mesh, faces, depth_m):
    core = {vertex for face in faces for vertex in mesh.polygons[face].vertices}
    neighbors = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    rings = {i: 0 for i in core}
    frontier = core
    for depth in (1, 2):
        next_frontier = set()
        for i in frontier:
            for j in neighbors[i]:
                if j not in rings:
                    rings[j] = depth
                    next_frontier.add(j)
        frontier = next_frontier
    for i, depth in rings.items():
        amount = depth_m * (1, .5, 1 / 6)[depth]
        mesh.vertices[i].co.y += amount
        if mesh.shape_keys:
            for key in mesh.shape_keys.key_blocks:
                key.data[i].co.y += amount
    mesh.update()
    return {"core_vertices": len(core), "changed_vertices": len(rings),
            "depth_m": depth_m}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--shin-mm", type=float, default=12)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not 0 <= args.shin_mm <= 40:
        parser.error("--shin-mm must be between 0 and 40")
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    mesh = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"].data
    assert len(mesh.polygons) == 14722 and len(mesh.shape_keys.key_blocks) == 2
    toe = recess(mesh, TOE_FACES, .018)
    shin = recess(mesh, SHIN_FACES, args.shin_mm / 1000)
    assert len(mesh.polygons) == 14722 and len(mesh.shape_keys.key_blocks) == 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = {"source": str(args.source), "output": str(args.output),
              "toe": toe, "shin": shin, "status": "visual_rejected_probe"}
    args.output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print("HIND_INNER_RECESS " + json.dumps(report))


if __name__ == "__main__":
    main()
