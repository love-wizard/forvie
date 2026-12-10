"""Map the visible mesh, depth and UV continuity over a pet's facial region.

Usage: blender --python-exit-code 1 -b --python script/audit-pet-visible-surface.py -- SOURCE.blend REGION.json REPORT.json

REGION.json specifies mesh_names and step_m in Blender world coordinates.
For the default front view, give origin_x, y_range and z_range; rays travel
along -X. For a side view, set ray_axis to "y" and give origin_y, x_range and
z_range; rays travel along +Y. This chooses the visible layer before remodeling.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def uv_at(obj, face_index, local_point):
    mesh = obj.data
    polygon = mesh.polygons[face_index]
    if len(polygon.vertices) != 3 or not mesh.uv_layers.active:
        return None
    a, b, c = [mesh.vertices[index].co for index in polygon.vertices]
    ab, ac, ap = b - a, c - a, local_point - a
    aa, ab_ac, cc = ab.dot(ab), ab.dot(ac), ac.dot(ac)
    denominator = aa * cc - ab_ac * ab_ac
    if abs(denominator) < 1e-12:
        return None
    beta = (cc * ap.dot(ab) - ab_ac * ap.dot(ac)) / denominator
    gamma = (aa * ap.dot(ac) - ab_ac * ap.dot(ab)) / denominator
    weights = (1 - beta - gamma, beta, gamma)
    data = mesh.uv_layers.active.data
    uv = sum((data[loop].uv * weight for loop, weight in zip(
        polygon.loop_indices, weights)), Vector((0, 0)))
    return [round(float(value), 6) for value in uv]


def sample_count(bounds, step):
    span = bounds[1] - bounds[0]
    count = round(span / step)
    if count <= 0 or not math.isclose(count * step, span, abs_tol=1e-7):
        raise ValueError("Range must contain a positive whole number of steps")
    return count + 1


def inspect(source, region):
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
    meshes = [bpy.data.objects[name] for name in region["mesh_names"]]
    if any(obj.type != "MESH" for obj in meshes):
        raise ValueError("mesh_names must refer to mesh objects")
    step = float(region["step_m"])
    if step <= 0:
        raise ValueError("step_m must be positive")
    axis = region.get("ray_axis", "x")
    if axis not in ("x", "y"):
        raise ValueError("ray_axis must be x or y")
    horizontal = "y" if axis == "x" else "x"
    horizontal_range, z_range = region[f"{horizontal}_range"], region["z_range"]
    nh, nz = sample_count(horizontal_range, step), sample_count(z_range, step)
    direction = Vector((-1, 0, 0)) if axis == "x" else Vector((0, 1, 0))
    depth_key = f"depth_{axis}_m"
    samples = []
    for zi in range(nz):
        row = []
        z = z_range[0] + zi * step
        for hi in range(nh):
            h = horizontal_range[0] + hi * step
            origin = (Vector((region["origin_x"], h, z)) if axis == "x" else
                      Vector((h, region["origin_y"], z)))
            nearest = None
            for obj in meshes:
                local_origin = obj.matrix_world.inverted() @ origin
                local_direction = (obj.matrix_world.inverted().to_3x3()
                                   @ direction).normalized()
                hit, local_point, _, face_index = obj.ray_cast(
                    local_origin, local_direction)
                if not hit:
                    continue
                world_point = obj.matrix_world @ local_point
                distance = (world_point - origin).dot(direction)
                if distance < 0 or (nearest and distance >= nearest[0]):
                    continue
                polygon = obj.data.polygons[face_index]
                material = obj.data.materials[polygon.material_index]
                nearest = (distance, {
                    "mesh": obj.name,
                    "material": material.name if material else None,
                    "face_index": face_index,
                    depth_key: round(float(world_point.x if axis == "x" else
                                           world_point.y), 6),
                    "uv": uv_at(obj, face_index, local_point),
                })
            row.append(nearest[1] if nearest else None)
        samples.append(row)
    edges = []
    for zi in range(nz):
        for hi in range(nh):
            a = samples[zi][hi]
            if a is None:
                continue
            for other_z, other_h in ((zi + 1, hi), (zi, hi + 1)):
                if other_z >= nz or other_h >= nh:
                    continue
                b = samples[other_z][other_h]
                if b is None:
                    continue
                uv_gap = (math.dist(a["uv"], b["uv"])
                          if a["uv"] is not None and b["uv"] is not None else None)
                depth_gap = abs(a[depth_key] - b[depth_key])
                if a["mesh"] != b["mesh"] or depth_gap > 0.015 or (
                        uv_gap is not None and uv_gap > 0.08):
                    edges.append({"a": [hi, zi], "b": [other_h, other_z],
                                  "mesh_change": a["mesh"] != b["mesh"],
                                  "depth_gap_m": round(depth_gap, 6),
                                  "uv_gap": round(uv_gap, 6) if uv_gap is not None else None})
    return {"source": str(source), "region": region,
            "grid": {f"{horizontal}_count": nh, "z_count": nz, "hit_count": sum(
                item is not None for row in samples for item in row)},
            "samples": samples, "discontinuities": edges}


if __name__ == "__main__":
    if "--" not in sys.argv or len(sys.argv[sys.argv.index("--") + 1:]) != 3:
        raise SystemExit(__doc__)
    source, region_path, report_path = map(Path, sys.argv[sys.argv.index("--") + 1:])
    result = inspect(source, json.loads(region_path.read_text()))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2) + "\n")
    print("VISIBLE_SURFACE_AUDIT " + json.dumps({
        "grid": result["grid"], "discontinuities": len(result["discontinuities"]),
        "report": str(report_path)}))
