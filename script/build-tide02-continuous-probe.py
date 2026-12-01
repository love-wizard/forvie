"""Fuse Tide 02 blockout volumes into one topology probe for review.

Run after build-tide02-blockout.py. This voxel result is a sculpt/retopology
reference; decimation alone cannot supply deformation loops or facial controls.
"""

from __future__ import annotations

import json
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/tide02/blockout-v1/tide02-blockout-v1.blend"
OUT = ROOT / "art/tide02/continuous-probe-v1"
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene

prefixes = ("Body |", "Head |", "Lower face", "Chest bib", "Ear ", "Muzzle lobe", "Leg ", "Paw ", "Toe ", "Tail |")
volumes = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(prefixes)]
assert len(volumes) >= 30, f"Expected full body volumes, got {len(volumes)}"

for obj in scene.objects:
    obj.select_set(False)
for obj in volumes:
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.context.view_layer.objects.active = volumes[0]
bpy.ops.object.join()
body = bpy.context.object
body.name = "Tide02 | fused body retopology reference"
body.data.remesh_voxel_size = 0.028
bpy.ops.object.voxel_remesh()

decimate = body.modifiers.new("Mobile budget shape probe", "DECIMATE")
decimate.ratio = min(1, 14000 / max(1, len(body.data.polygons) * 2))
bpy.context.view_layer.objects.active = body
bpy.ops.object.modifier_apply(modifier=decimate.name)

# Gray review material avoids implying that the lost fur colors survived fusion.
body.data.materials.clear()
mat = bpy.data.materials.new("Topology probe | neutral gray")
mat.diffuse_color = (0.56, 0.64, 0.68, 1)
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = mat.diffuse_color
body.data.materials.append(mat)
for poly in body.data.polygons:
    poly.use_smooth = True

for obj in scene.objects:
    if obj.type in {"MESH", "CURVE"} and obj != body and not obj.name.startswith("Review floor"):
        obj.hide_render = True
        obj.hide_viewport = True

for obj in scene.objects:
    obj.select_set(False)
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(island_margin=0.01)
bpy.ops.object.mode_set(mode="OBJECT")

camera = scene.camera
target = Vector((0, 0.12, 0.80))
views = {
    "front": (0, -5, 1.55),
    "left": (-5, 0, 1.55),
    "back": (0, 5, 1.55),
    "three-quarter": (-3.5, -4.2, 1.8),
}
for name, pos in views.items():
    camera.location = pos
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / f"tide02-continuous-{name}.png")
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "tide02-continuous-probe-v1.blend"))
bpy.ops.export_scene.gltf(filepath=str(OUT / "tide02-continuous-probe-v1.glb"), export_format="GLB", use_selection=True)

report = {
    "status": "topology probe only; needs sculpt, retopology, materials and rig",
    "source": str(SOURCE.relative_to(ROOT)),
    "voxel_size": 0.028,
    "vertices": len(body.data.vertices),
    "triangles": sum(len(poly.vertices) - 2 for poly in body.data.polygons),
    "source_connected_components": None,
    "uv_layers": len(body.data.uv_layers),
    "materials": len(body.data.materials),
    "bones": 0,
    "shape_keys": 0,
    "actions": 0,
}

parent = list(range(len(body.data.vertices)))


def root(index):
    while parent[index] != index:
        parent[index] = parent[parent[index]]
        index = parent[index]
    return index


for poly in body.data.polygons:
    first = root(poly.vertices[0])
    for vertex in poly.vertices[1:]:
        parent[root(vertex)] = first
report["source_connected_components"] = len({root(i) for i in range(len(parent))})

(OUT / "tide02-continuous-probe-v1.json").write_text(json.dumps(report, indent=2) + "\n")
print("TIDE02_CONTINUOUS", json.dumps(report))
