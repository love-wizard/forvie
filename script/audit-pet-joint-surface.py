"""Locate the visible skin in front of an animated joint from a review camera.

Run with Blender:
  blender -b --python-exit-code 1 --python script/audit-pet-joint-surface.py -- \
    ACTION.blend REPORT.json --frame 16 --armature ARMATURE --mesh MESH \
    --bone hind_l_upper --bone hind_r_upper

The depth and weights diagnose a hidden bend; neither value approves a pose.
"""

import argparse
import json
import sys
from pathlib import Path


def joint_surface_depth(joint_distance, hit_distance):
    """Positive means the first visible surface is in front of the joint."""
    return round(joint_distance - hit_distance, 6)


def inspect(args):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    scene = bpy.context.scene
    scene.frame_set(args.frame)
    armature = bpy.data.objects[args.armature]
    mesh = bpy.data.objects[args.mesh]
    camera = bpy.data.objects[args.camera] if args.camera else scene.camera
    if armature.type != "ARMATURE" or mesh.type != "MESH" or camera is None or camera.type != "CAMERA":
        raise ValueError("Expected an armature, mesh and review camera")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    posed_armature = armature.evaluated_get(depsgraph)
    toward_camera = camera.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    rows = []
    for bone_name in args.bone:
        bone = posed_armature.pose.bones[bone_name]
        joint = posed_armature.matrix_world @ getattr(bone, args.endpoint)
        projection = world_to_camera_view(scene, camera, joint)
        origin = joint + (toward_camera * 2 if camera.data.type == "ORTHO"
                          else (camera.matrix_world.translation - joint).normalized() * 2)
        direction = (joint - origin).normalized()
        hit, location, _, face, hit_obj, _ = scene.ray_cast(
            depsgraph, origin, direction, distance=5)
        row = {
            "bone": bone_name,
            "endpoint": args.endpoint,
            "joint_world_m": [round(float(v), 6) for v in joint],
            "pixel": [round(projection.x * args.resolution),
                      round((1 - projection.y) * args.resolution)],
            "in_frame": bool(0 <= projection.x <= 1 and 0 <= projection.y <= 1
                             and projection.z > 0),
            "first_mesh": hit_obj.original.name if hit else None,
            "first_face": face if hit else None,
            "joint_to_visible_skin_m": joint_surface_depth(
                (joint - origin).length, (location - origin).length) if hit else None,
        }
        if hit and hit_obj.original == mesh and 0 <= face < len(mesh.data.polygons):
            polygon = mesh.data.polygons[face]
            vertex_ids = list(polygon.vertices)
            rest_center = sum(
                (mesh.matrix_world @ mesh.data.vertices[index].co for index in vertex_ids),
                Vector((0, 0, 0)),
            ) / len(vertex_ids)
            row["visible_face_vertex_ids"] = vertex_ids
            row["visible_face_rest_center_world_m"] = [
                round(float(value), 6) for value in rest_center
            ]
            influences = {}
            for vertex_id in vertex_ids:
                for group in mesh.data.vertices[vertex_id].groups:
                    name = mesh.vertex_groups[group.group].name
                    influences[name] = influences.get(name, 0) + group.weight / len(polygon.vertices)
            row["visible_face_weights"] = dict(sorted(
                ((name, round(weight, 6)) for name, weight in influences.items()),
                key=lambda item: -item[1])[:8])
        rows.append(row)
    return {"source": str(args.source), "frame": args.frame,
            "camera": camera.name, "mesh": mesh.name, "joints": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--frame", type=int, required=True)
    parser.add_argument("--armature", required=True)
    parser.add_argument("--mesh", required=True)
    parser.add_argument("--camera")
    parser.add_argument("--bone", action="append", required=True)
    parser.add_argument("--endpoint", choices=("head", "tail"), default="tail")
    parser.add_argument("--resolution", type=int, default=700)
    args = parser.parse_args(argv if argv is not None else sys.argv[sys.argv.index("--") + 1:])
    if args.resolution <= 0:
        parser.error("resolution must be positive")
    report = inspect(args)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print("PET_JOINT_SURFACE " + json.dumps({"output": str(args.output),
                                             "joints": report["joints"]}))


if __name__ == "__main__":
    main()
