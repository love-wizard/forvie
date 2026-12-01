"""Render the downloaded fox in three animation poses for visual asset review.

Run: blender -b --factory-startup --python script/render-fox-base-review.py
"""

from pathlib import Path
import sys

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/fox-base/fox-original.glb"
OUTPUT = ROOT / "art/forest01/fox-base"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))

# A reversible material graph preview. The original texture and GLB stay intact.
if "--moss" in sys.argv:
    for material in bpy.data.materials:
        if not material.name.startswith("Fox_Material"):
            continue
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        base = next(n for n in nodes if n.type == "TEX_IMAGE" and n.image and "base_color" in n.image.name)
        principled = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        hsv = nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value = 0.70
        hsv.inputs["Saturation"].default_value = 0.58
        brightness = nodes.new("ShaderNodeRGBToBW")
        brightness_mask = nodes.new("ShaderNodeMapRange")
        brightness_mask.interpolation_type = "SMOOTHSTEP"
        brightness_mask.inputs["From Min"].default_value = 0.14
        brightness_mask.inputs["From Max"].default_value = 0.38
        brightness_mask.inputs["To Min"].default_value = 1.0
        brightness_mask.inputs["To Max"].default_value = 0.0
        mask_strength = nodes.new("ShaderNodeMath")
        mask_strength.operation = "MULTIPLY"
        mask_strength.inputs[1].default_value = 0.78
        links.new(base.outputs["Color"], brightness.inputs["Color"])
        links.new(brightness.outputs["Val"], brightness_mask.inputs["Value"])
        links.new(base.outputs["Color"], hsv.inputs["Color"])
        links.new(brightness_mask.outputs["Result"], mask_strength.inputs[0])
        links.new(mask_strength.outputs[0], hsv.inputs["Fac"])
        links.new(hsv.outputs["Color"], principled.inputs["Base Color"])
        principled.inputs["Metallic"].default_value = 0.0

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = True
scene.world.color = (0.25, 0.25, 0.25)

def area_light(name, location, power, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector((0, 0, 0.14)) - obj.location).to_track_quat("-Z", "Y").to_euler()


area_light("Softbox", (0.4, -1.2, 1.6), 85, 1.8)
area_light("Rim", (-0.6, 0.9, 1.0), 55, 1.2)

camera_data = bpy.data.cameras.new("Review Camera")
camera = bpy.data.objects.new("Review Camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = 1.35
camera.location = (1.2, -1.5, 0.65)
target = Vector((0, 0, 0.14))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()

if "--turntable" in sys.argv:
    frames = [(250, "fox-front"), (250, "fox-right"), (250, "fox-back"), (250, "fox-left")]
    positions = [(0, -1.8, 0.52), (1.8, 0, 0.52), (0, 1.8, 0.52), (-1.8, 0, 0.52)]
elif "--moss" in sys.argv:
    frames = [(250, "moss-color-study")]
    positions = [tuple(camera.location)]
else:
    frames = [(0, "wake-start"), (250, "wake-middle"), (493, "wake-end")]
    positions = [tuple(camera.location)] * len(frames)
for (frame, name), position in zip(frames, positions):
    scene.frame_set(frame)
    camera.location = position
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUTPUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {scene.render.filepath}")

if "--moss" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "fox-moss-color-study.blend"))
