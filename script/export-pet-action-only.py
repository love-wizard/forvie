"""Export one editable Blender armature action to an animation-only USD layer.

Usage: blender --python-exit-code 1 -b --python script/export-pet-action-only.py -- SOURCE.blend ACTION_NAME OUTPUT.usdc

The raw layer may lack an ARKit SkelRoot. Package it with
repackage-pet-action-usdz.py and a compatible approved template USDZ.
"""

import sys
from pathlib import Path

import bpy


if "--" not in sys.argv or len(sys.argv[sys.argv.index("--") + 1:]) != 3:
    raise SystemExit(__doc__)
source, action_name, output = sys.argv[sys.argv.index("--") + 1:]
source, output = Path(source).resolve(), Path(output).resolve()
if output.suffix != ".usdc":
    raise ValueError("Output must be .usdc")
bpy.ops.wm.open_mainfile(filepath=str(source))
armatures = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]
if len(armatures) != 1:
    raise ValueError(f"Expected one armature, found {len(armatures)}")
armature = armatures[0]
action = armature.animation_data.action if armature.animation_data else None
if action is None or action.name != action_name:
    raise ValueError(f"Active action must be {action_name!r}, got {action.name if action else None!r}")
scene = bpy.context.scene
scene.frame_start, scene.frame_end = map(int, action.frame_range)
scene.frame_set(scene.frame_start)
bpy.ops.object.select_all(action="DESELECT")
armature.select_set(True)
bpy.context.view_layer.objects.active = armature
output.parent.mkdir(parents=True, exist_ok=True)
result = bpy.ops.wm.usd_export(
    filepath=str(output),
    selected_objects_only=True,
    export_animation=True,
    export_armatures=True,
    export_meshes=False,
)
if "FINISHED" not in result or not output.is_file():
    raise RuntimeError(f"USD export failed: {result}")
print(f"ACTION_ONLY_EXPORT {action.name} {scene.frame_start}-{scene.frame_end} {output}")
