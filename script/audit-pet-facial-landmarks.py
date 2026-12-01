"""Raycast facial landmarks onto editable pet meshes and record material/UV ownership.

Usage: blender --python-exit-code 1 -b --python script/audit-pet-facial-landmarks.py -- SOURCE.blend LANDMARKS.json REPORT.json

LANDMARKS.json contains mesh_names and landmarks with name, origin, direction.
Coordinates are Blender world meters. The nearest hit on the named meshes wins.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def interpolated_uv(mesh, polygon, point):
    if len(polygon.vertices) != 3 or not mesh.uv_layers.active:
        return None
    a, b, c = [mesh.vertices[index].co for index in polygon.vertices]
    ab, ac, ap = b - a, c - a, point - a
    aa, ab_ac, cc = ab.dot(ab), ab.dot(ac), ac.dot(ac)
    ap_ab, ap_ac = ap.dot(ab), ap.dot(ac)
    denominator = aa * cc - ab_ac * ab_ac
    if abs(denominator) < 1e-12:
        return None
    beta = (cc * ap_ab - ab_ac * ap_ac) / denominator
    gamma = (aa * ap_ac - ab_ac * ap_ab) / denominator
    weights = (1 - beta - gamma, beta, gamma)
    uv_data = mesh.uv_layers.active.data
    uv = sum((uv_data[loop].uv * weight for loop, weight in zip(
        polygon.loop_indices, weights)), Vector((0, 0)))
    return [round(float(value), 6) for value in uv]


def inspect(source, definitions):
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
    meshes = []
    for name in definitions["mesh_names"]:
        obj = bpy.data.objects[name]
        if obj.type != "MESH":
            raise ValueError(f"Not a mesh: {name}")
        meshes.append(obj)
    report = {"source": str(source), "landmarks": {}}
    for item in definitions["landmarks"]:
        origin = Vector(item["origin"])
        direction = Vector(item["direction"])
        if direction.length < 1e-9:
            raise ValueError(f"Zero ray direction: {item['name']}")
        direction.normalize()
        nearest = None
        for obj in meshes:
            to_local = obj.matrix_world.inverted()
            local_origin = to_local @ origin
            local_direction = (to_local.to_3x3() @ direction).normalized()
            hit, local_point, _, face_index = obj.ray_cast(local_origin, local_direction)
            if not hit:
                continue
            world_point = obj.matrix_world @ local_point
            distance = (world_point - origin).dot(direction)
            if distance < 0 or (nearest is not None and distance >= nearest[0]):
                continue
            polygon = obj.data.polygons[face_index]
            material = obj.data.materials[polygon.material_index]
            nearest = (distance, {
                "mesh": obj.name,
                "material": material.name if material else None,
                "face_index": face_index,
                "distance_m": round(float(distance), 6),
                "uv": interpolated_uv(obj.data, polygon, local_point),
                "world_point": [round(float(value), 6) for value in world_point],
            })
        report["landmarks"][item["name"]] = nearest[1] if nearest else None
    return report


if __name__ == "__main__":
    if "--" not in sys.argv or len(sys.argv[sys.argv.index("--") + 1:]) != 3:
        raise SystemExit(__doc__)
    source, definitions_path, report_path = map(
        Path, sys.argv[sys.argv.index("--") + 1:]
    )
    result = inspect(source, json.loads(definitions_path.read_text()))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("FACIAL_LANDMARK_AUDIT " + json.dumps(result))
