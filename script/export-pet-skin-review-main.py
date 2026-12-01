"""Export an isolated skinned main USDZ with a known idle action.

Usage: blender -b --python script/export-pet-skin-review-main.py -- WEIGHTED.blend IDLE_SOURCE.blend TARGET.usdz
Used to compare a weight-only candidate in RealityKit without touching the
production mother asset or its existing animation packages.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import bpy


weighted, idle_source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(weighted.resolve()))
armature = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
mesh = next(obj for obj in bpy.data.objects if obj.type == "MESH" and any(
    modifier.type == "ARMATURE" and modifier.object == armature for modifier in obj.modifiers
))
idle_name = "WB_FS_v1.0_HeroIdle_8s_review"
with bpy.data.libraries.load(str(idle_source.resolve())) as (source, destination):
    assert idle_name in source.actions
    destination.actions = [idle_name]
idle = bpy.data.actions[idle_name]
armature.animation_data_create()
armature.animation_data.action = idle
scene = bpy.context.scene
scene.frame_start, scene.frame_end = map(int, idle.frame_range)
scene.frame_set(scene.frame_start)
image = bpy.data.images["WB mobile nearest-surface color"]
texture = Path(bpy.path.abspath(image.filepath))
assert texture.is_file() and texture.name == "WB-mobile-nearest-color.png"

bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True)
armature.select_set(True)
bpy.context.view_layer.objects.active = armature
target.parent.mkdir(parents=True, exist_ok=True)
texture_dir = target.parent / "textures"
texture_dir.mkdir(parents=True, exist_ok=True)
canonical_texture = texture_dir / texture.name
if texture.resolve() != canonical_texture.resolve():
    shutil.copy2(texture, canonical_texture)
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
    "source": str(weighted), "idle_source": str(idle_source),
    "action": idle_name, "frame_range": [scene.frame_start, scene.frame_end],
    "vertices": len(mesh.data.vertices), "bones": len(armature.data.bones),
    "usd_result": sorted(result), "usdz_bytes": target.stat().st_size,
    "status": "diagnostic_candidate_only",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("SKIN_REVIEW_MAIN " + json.dumps(report))
