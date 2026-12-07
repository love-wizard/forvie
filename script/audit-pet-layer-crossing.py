"""Compare first visible mesh layers in two identically posed Blender assets.

Example:
  blender -b --python-exit-code 1 --python script/audit-pet-layer-crossing.py -- \
    SOURCE.blend CANDIDATE.blend REPORT.json --mesh MESH --bone front_l_upper \
    --bone front_r_upper --bend 35 --center=-.06,0,-.37 \
    --offset 0,-2,.28 --scale .42 --rect 190,380,325,520 --resolution 600

Faces newly facing away at the first ray hit indicate a possible crossing of
overlapping shells. This is a diagnostic, never a visual approval by itself.
"""

import argparse
from collections import Counter
import json
import math
import sys
from pathlib import Path


def vector(value):
    parts = tuple(float(part) for part in value.split(","))
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("Expected X,Y,Z")
    return parts


def rect(value):
    parts = tuple(int(part) for part in value.split(","))
    if len(parts) != 4 or parts[0] > parts[2] or parts[1] > parts[3]:
        raise argparse.ArgumentTypeError("Expected X0,Y0,X1,Y1")
    return parts


def newly_exposed(source, candidate, threshold=0.1):
    """Return pixel/face records where an outward source becomes a backface."""
    return [
        {"pixel": list(pixel), "source_face": before[0],
         "candidate_face": after[0], "source_facing": before[1],
         "candidate_facing": after[1]}
        for pixel, before in source.items()
        if before is not None
        for after in [candidate[pixel]]
        if after is not None and before[1] > threshold and after[1] < -threshold
    ]


def sample(path, args):
    import bpy
    from mathutils import Quaternion, Vector

    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()))
    scene = bpy.context.scene
    obj = bpy.data.objects[args.mesh]
    arm = obj.parent
    arm.animation_data_create()
    arm.animation_data.action = None
    for bone in arm.pose.bones:
        bone.location = (0, 0, 0)
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.scale = (1, 1, 1)
    for name in args.bone:
        bone = arm.pose.bones[name]
        axis = bone.bone.matrix_local.to_quaternion().inverted() @ Vector((0, 1, 0))
        bone.rotation_quaternion = Quaternion(axis, math.radians(args.bend))

    center = Vector(args.center)
    camera_data = bpy.data.cameras.new("Layer crossing audit")
    camera = bpy.data.objects.new("Layer crossing audit", camera_data)
    scene.collection.objects.link(camera)
    camera.location = center + Vector(args.offset)
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = args.scale
    scene.camera = camera
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    direction = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    x0, y0, x1, y1 = args.rect
    result = {}
    for x in range(x0, x1 + 1, args.stride):
        for y in range(y0, y1 + 1, args.stride):
            local = Vector(((x / args.resolution - .5) * args.scale,
                            (.5 - y / args.resolution) * args.scale, 0))
            origin = camera.matrix_world @ local
            hit, _, normal, face, hit_obj, _ = scene.ray_cast(depsgraph, origin, direction)
            result[(x, y)] = (face, round(normal.dot(-direction), 5)) if hit and hit_obj.name == obj.name else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mesh", required=True)
    parser.add_argument("--bone", action="append", default=[])
    parser.add_argument("--bend", type=float, default=0)
    parser.add_argument("--center", type=vector, required=True)
    parser.add_argument("--offset", type=vector, required=True)
    parser.add_argument("--scale", type=float, required=True)
    parser.add_argument("--rect", type=rect, required=True)
    parser.add_argument("--resolution", type=int, default=600)
    parser.add_argument("--stride", type=int, default=4)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.stride < 1 or args.resolution < 1 or args.scale <= 0:
        parser.error("stride, resolution and scale must be positive")
    if not (0 <= args.rect[0] <= args.rect[2] < args.resolution and
            0 <= args.rect[1] <= args.rect[3] < args.resolution):
        parser.error("rect must fit inside the image")
    source = sample(args.source, args)
    candidate = sample(args.candidate, args)
    exposed = newly_exposed(source, candidate)
    faces = Counter(row["candidate_face"] for row in exposed)
    report = {"source": str(args.source), "candidate": str(args.candidate),
              "sample_count": len(source), "new_backface_pixels": len(exposed),
              "candidate_faces": dict(faces.most_common()), "exposed": exposed}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print("PET_LAYER_CROSSING " + json.dumps({key: value for key, value in report.items()
                                                if key != "exposed"}))


if __name__ == "__main__":
    main()
