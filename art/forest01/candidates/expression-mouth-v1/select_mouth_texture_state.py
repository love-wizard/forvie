"""Save a review copy with one of the baked mouth panel texture states."""

import sys
from pathlib import Path

import bpy


source, target, state = sys.argv[sys.argv.index("--") + 1:][:3]
assert state in {"neutral", "smile"}
bpy.ops.wm.open_mainfile(filepath=str(Path(source).resolve()))
panel = bpy.data.objects["WB_FS_mouth_surface_panel_candidate"]
material = panel.data.materials[0]
texture = next(node for node in material.node_tree.nodes
               if node.type == "TEX_IMAGE" and node.image and
               node.image.name.startswith("mouth-panel-smile-atlas"))
texture.image = bpy.data.images.load(str(Path(source).with_name(
    f"mouth-panel-{state}-atlas-v2.png").resolve()), check_existing=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(Path(target).resolve()))
