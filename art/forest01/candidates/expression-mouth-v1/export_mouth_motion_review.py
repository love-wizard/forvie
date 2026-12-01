"""Export an isolated full-model mouth animation for RealityKit diagnosis."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
armature = body.parent
assert len(armature.data.bones) == 31
key = body.data.shape_keys.key_blocks["MouthOpen"]
assert key.value == 0
for frame, value in ((1, 0), (7, 0), (13, .5), (19, 1),
                     (25, 1), (31, .5), (37, 0)):
    key.value = value
    key.keyframe_insert(data_path="value", frame=frame)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 37
scene.render.fps = 24
scene.frame_set(1)

image = bpy.data.images["WB mobile nearest-surface color"]
texture = Path(bpy.path.abspath(image.filepath))
assert texture.is_file(), texture
target.parent.mkdir(parents=True, exist_ok=True)
texture_dir = target.parent / "textures"
texture_dir.mkdir(parents=True, exist_ok=True)
canonical = texture_dir / texture.name
if canonical.resolve() != texture.resolve():
    shutil.copy2(texture, canonical)
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
armature.select_set(True)
bpy.context.view_layer.objects.active = armature
payload = target.with_suffix(".usdc")
result = bpy.ops.wm.usd_export(
    filepath=str(payload.resolve()), selected_objects_only=True,
    export_animation=True, export_armatures=True, export_shapekeys=True,
    export_uvmaps=True, export_materials=True, generate_preview_surface=True,
    export_textures_mode="NEW",
)
subprocess.run([shutil.which("usdzip") or "usdzip", "-a", payload.name, target.name],
               cwd=target.parent.resolve(), check=True)
report = {
    "source": str(source), "frame_range": [1, 37], "fps": 24,
    "bones": len(armature.data.bones), "usd_result": sorted(result),
    "status": "isolated_full_model_diagnostic_only",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("MOUTH_MOTION_REVIEW " + json.dumps(report))
