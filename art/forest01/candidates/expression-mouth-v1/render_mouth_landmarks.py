"""Place small colored probes on the actual frontmost mouth surface."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


source, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Mouth landmarks world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.8, .8, .8, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .8
light_data = bpy.data.lights.new("Mouth landmarks softbox", "AREA")
light = bpy.data.objects.new("Mouth landmarks softbox", light_data)
scene.collection.objects.link(light)
light.location = (.8, -1.3, 1.2)
light_data.energy, light_data.size = 280, 1.5
camera_data = bpy.data.cameras.new("Mouth landmarks camera")
camera = bpy.data.objects.new("Mouth landmarks camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = .27
center = Vector((.32, -.066, .16))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
surface = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
colors = {0.07: (.8, .02, .02, 1), 0.08: (.02, .8, .02, 1),
          0.09: (.02, .15, 1, 1)}
for z, rgba in colors.items():
    material = bpy.data.materials.new(f"probe z={z}")
    material.diffuse_color = rgba
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = rgba
    emission.inputs["Strength"].default_value = 3
    material.node_tree.links.new(emission.outputs[0], out.inputs[0])
    for y in (-.11, -.10, -.09, -.08, -.07, -.06):
        point, _, _, _ = surface.ray_cast(Vector((.7, y, z)), Vector((-1, 0, 0)))
        if point is None:
            continue
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4,
                                             radius=.0025, location=point + Vector((.003, 0, 0)))
        marker = bpy.context.object
        marker.name = f"mouth y={y} z={z}"
        marker.data.materials.append(material)
for view, offset in (("front", (.68, -.424, .07)),
                     ("side", (.10, -.8, .07))):
    camera.location = center + Vector(offset)
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str((output / f"landmarks-{view}.png").resolve())
    bpy.ops.render.render(write_still=True)
