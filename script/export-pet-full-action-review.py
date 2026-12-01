"""Export an editable skinned pet action as a self-contained review USDZ.

Usage: blender --python-exit-code 1 -b --python script/export-pet-full-action-review.py -- SOURCE.blend TARGET.usdz ACTION_NAME [--no-shape-keys]
This is a diagnostic full-model package, never a production animation-only clip.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
action_name = sys.argv[sys.argv.index("--") + 3]
remove_shape_keys = "--no-shape-keys" in sys.argv[sys.argv.index("--") + 4:]
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
armature = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
mesh = next(obj for obj in bpy.data.objects if obj.type == "MESH" and any(
    modifier.type == "ARMATURE" and modifier.object == armature for modifier in obj.modifiers
))
assert armature.animation_data and armature.animation_data.action
assert armature.animation_data.action.name == action_name
assert len(armature.data.bones) == 31
assert len(mesh.data.vertices) > 7000
if remove_shape_keys:
    mesh.shape_key_clear()
action = armature.animation_data.action
scene = bpy.context.scene
scene.frame_start, scene.frame_end = map(int, action.frame_range)
scene.frame_set(scene.frame_start)

image = bpy.data.images["WB mobile nearest-surface color"]
texture = Path(bpy.path.abspath(image.filepath))
assert texture.is_file(), texture
target.parent.mkdir(parents=True, exist_ok=True)
texture_dir = target.parent / "textures"
texture_dir.mkdir(parents=True, exist_ok=True)
canonical_texture = texture_dir / texture.name
if texture.resolve() != canonical_texture.resolve():
    shutil.copy2(texture, canonical_texture)

bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
armature.select_set(True)
bpy.context.view_layer.objects.active = armature
payload = target.with_suffix(".usdc")
result = bpy.ops.wm.usd_export(
    filepath=str(payload.resolve()),
    selected_objects_only=True,
    export_animation=True,
    export_armatures=True,
    export_shapekeys=True,
    export_uvmaps=True,
    export_materials=True,
    generate_preview_surface=True,
    export_textures_mode="NEW",
)
subprocess.run([shutil.which("usdzip") or "usdzip", "-a", payload.name, target.name],
               cwd=target.parent.resolve(), check=True)
report = {
    "source": str(source), "action": action.name,
    "frame_range": [scene.frame_start, scene.frame_end],
    "vertices": len(mesh.data.vertices), "bones": len(armature.data.bones),
    "shape_keys_removed": remove_shape_keys,
    "usd_result": sorted(result), "usdz_bytes": target.stat().st_size,
    "status": "isolated_full_model_review_only",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("FULL_ACTION_REVIEW " + json.dumps(report))
