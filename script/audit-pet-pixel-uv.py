"""Map a rendered review pixel to its evaluated mesh face and UV coordinate.

Usage:
  blender -b --python script/audit-pet-pixel-uv.py -- SOURCE.blend PROFILE.json \
    --clip GreetBow --frame 23 --view front --resolution 1024 \
    --camera-scale .55 --pixel 543,566 --pixel 612,560

Use the same camera settings as render-pet-motion-review.py. This is a
diagnostic: a ray hit or UV color does not by itself approve surface quality.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import barycentric_transform


def parse_pixel(value: str) -> tuple[int, int]:
    try:
        x, y = (int(part) for part in value.split(","))
    except (ValueError, TypeError) as error:
        raise argparse.ArgumentTypeError("Expected X,Y pixel coordinates") from error
    return x, y


def audit(args: argparse.Namespace) -> dict:
    profile = json.loads(args.profile.read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    scene = bpy.context.scene
    if args.clip:
        action_name = profile["asset_prefix"] + "_" + args.clip
        armature = bpy.data.objects[profile["armature"]]
        armature.animation_data_create()
        armature.animation_data.action = bpy.data.actions[action_name]
    scene.frame_set(args.frame)
    cfg = profile["review_camera"]
    center = Vector(cfg["center"])
    if args.view == "threequarter":
        offset = (Vector(cfg["front_offset"]) + Vector(cfg["side_offset"])) * .5
    else:
        offset = Vector(cfg[args.view + "_offset"])
    camera_data = bpy.data.cameras.new("Pixel UV audit camera")
    camera = bpy.data.objects.new("Pixel UV audit camera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = center + offset
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = cfg["ortho_scale"] * args.camera_scale
    scene.camera = camera
    scene.render.resolution_x = args.resolution
    scene.render.resolution_y = args.resolution
    scene.render.resolution_percentage = 100
    # A newly created camera's matrix_world is stale until the view layer updates.
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    direction = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))

    results = []
    for x, y in args.pixel:
        if not (0 <= x < args.resolution and 0 <= y < args.resolution):
            raise ValueError(f"Pixel {(x, y)} is outside {args.resolution} square image")
        local = Vector(((x / args.resolution - .5) * camera_data.ortho_scale,
                        (.5 - y / args.resolution) * camera_data.ortho_scale, 0))
        origin = camera.matrix_world @ local
        hit, location, _, face_index, obj, matrix = scene.ray_cast(
            depsgraph, origin, direction
        )
        result = {"pixel": [x, y], "hit": bool(hit)}
        if hit:
            mesh = obj.to_mesh()
            try:
                polygon = mesh.polygons[face_index]
                if len(polygon.vertices) != 3 or mesh.uv_layers.active is None:
                    raise ValueError("The hit face must be a triangle with an active UV map")
                vertex_points = [mesh.vertices[index].co for index in polygon.vertices]
                uv_points = [mesh.uv_layers.active.data[index].uv
                             for index in polygon.loop_indices]
                local_hit = matrix.inverted() @ location
                uv = barycentric_transform(
                    local_hit, *vertex_points,
                    *(Vector((point.x, point.y, 0)) for point in uv_points)
                )
                result.update({
                    "object": obj.name,
                    "face": face_index,
                    "vertices": list(polygon.vertices),
                    "material": obj.material_slots[polygon.material_index].name,
                    "uv": [round(uv.x, 6), round(uv.y, 6)],
                    "world": [round(value, 6) for value in location],
                })
            finally:
                obj.to_mesh_clear()
        results.append(result)
    return {"source": str(args.source), "view": args.view,
            "frame": args.frame, "resolution": args.resolution,
            "camera_scale": args.camera_scale, "samples": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--clip")
    parser.add_argument("--frame", type=int, required=True)
    parser.add_argument("--view", choices=("front", "side", "threequarter"), required=True)
    parser.add_argument("--resolution", type=int, default=480)
    parser.add_argument("--camera-scale", type=float, default=1)
    parser.add_argument("--pixel", type=parse_pixel, action="append", required=True)
    arguments = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    print("PET_PIXEL_UV " + json.dumps(audit(arguments), ensure_ascii=False))
