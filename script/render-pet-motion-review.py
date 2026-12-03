"""Batch-render onset, peak, and recovery of every compiled pet motion.

Usage: blender -b --python script/render-pet-motion-review.py -- \
       compiled.blend pet-profile.json motion-recipe.json output-dir [clip,...] [--unlit] [--views=side,front,threequarter]
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


arguments = sys.argv[sys.argv.index("--") + 1:]
source_path, profile_path, recipe_path, output_dir = map(Path, arguments[:4])
extras = arguments[4:]
unlit = "--unlit" in extras
view_arg = next((item.split("=", 1)[1] for item in extras
                 if item.startswith("--views=")), None)
views = tuple(view_arg.split(",")) if view_arg is not None else ("side", "front")
if not views or len(set(views)) != len(views) or any(
        view not in {"side", "front", "threequarter"} for view in views):
    raise ValueError(f"Invalid review views: {views}")
clip_filter = next((item for item in extras if not item.startswith("--")), None)
selected = set(clip_filter.split(",")) if clip_filter else None
profile = json.loads(profile_path.read_text())
recipe = json.loads(recipe_path.read_text())
output_dir.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
if unlit:
    # Separate dark texture or missing mesh from shadows on bent skin.
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        nodes = material.node_tree.nodes
        output = next((node for node in nodes if node.type == "OUTPUT_MATERIAL"), None)
        texture = next((node for node in nodes if node.type == "TEX_IMAGE" and node.image), None)
        if output and texture:
            emission = nodes.new("ShaderNodeEmission")
            emission.inputs["Strength"].default_value = 1
            material.node_tree.links.new(texture.outputs["Color"],
                                         emission.inputs["Color"])
            material.node_tree.links.new(emission.outputs["Emission"],
                                         output.inputs["Surface"])
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]
camera_config = profile["review_camera"]

scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.render.resolution_x = 480
scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Pet motion review world")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes.get("Background")
background.inputs["Color"].default_value = (0.75, 0.75, 0.75, 1)
background.inputs["Strength"].default_value = 0.8
light_data = bpy.data.lights.new("Pet motion review light", "AREA")
light = bpy.data.objects.new("Pet motion review light", light_data)
scene.collection.objects.link(light)
light.location = (2, -3, 3)
light_data.energy = 350
light_data.size = 3
camera_data = bpy.data.cameras.new("Pet motion review camera")
camera = bpy.data.objects.new("Pet motion review camera", camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = camera_config["ortho_scale"]
center = Vector(camera_config["center"])

manifest = {"source": str(source_path), "profile": str(profile_path),
            "recipe": str(recipe_path), "images": [],
            "lighting": "unlit" if unlit else "standard",
            "status": "visual_review_required"}
for clip in recipe["clips"]:
    name = clip["name"]
    if selected is not None and name not in selected:
        continue
    action_name = profile["asset_prefix"] + "_" + name
    action = bpy.data.actions[action_name]
    arm.animation_data_create()
    arm.animation_data.action = action
    for view in views:
        if view == "threequarter":
            offset = (Vector(camera_config["front_offset"]) +
                      Vector(camera_config["side_offset"])) * 0.5
        else:
            offset = Vector(camera_config[view + "_offset"])
        camera.location = center + offset
        camera.rotation_euler = (
            center - camera.location
        ).to_track_quat("-Z", "Y").to_euler()
        for frame in clip["review_frames"]:
            scene.frame_set(frame)
            image_path = output_dir / view / name / f"frame-{frame:03d}.png"
            image_path.parent.mkdir(parents=True, exist_ok=True)
            scene.render.filepath = str(image_path.resolve())
            bpy.ops.render.render(write_still=True)
            manifest["images"].append({"clip": name, "view": view,
                                       "frame": frame, "path": str(image_path)})

assert selected is None or {item["clip"] for item in manifest["images"]} == selected
(output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
print("PET_MOTION_REVIEW " + json.dumps({
    "clips": sorted({item["clip"] for item in manifest["images"]}),
    "images": len(manifest["images"]), "status": manifest["status"]
}))
