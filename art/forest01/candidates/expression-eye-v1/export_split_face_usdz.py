"""Export a neutral two-material Forest Spirit for RealityKit import review."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
extra_args = sys.argv[sys.argv.index("--") + 3:]
face_texture = next((Path(value.split("=", 1)[1]) for value in extra_args
                     if value.startswith("--face-texture=")), None)
expected_triangles = int(next((value.split("=", 1)[1] for value in extra_args
                               if value.startswith("--expected-triangles=")), "14958"))
mouth_motion = "--mouth-motion" in extra_args
mouth_open_static = "--mouth-open-static" in extra_args
mouth_open_baked = "--mouth-open-baked" in extra_args
assert sum((mouth_motion, mouth_open_static, mouth_open_baked)) <= 1
assert target.suffix == ".usdz"
target.parent.mkdir(parents=True, exist_ok=True)
payload = target.with_suffix(".usdc")
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
arm = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
face = bpy.data.objects["WB_FS_continuous_face_panel"]
assert len(arm.data.bones) == 31
triangles = sum(len(polygon.vertices) - 2 for obj in (body, face)
                for polygon in obj.data.polygons)
assert triangles == expected_triangles
if mouth_motion:
    mouth = body.data.shape_keys.key_blocks["MouthOpen"]
    assert mouth.value == 0
    for frame, value in ((1, 0), (7, 0), (13, .5), (19, 1),
                         (25, 1), (31, .5), (37, 0)):
        mouth.value = value
        mouth.keyframe_insert(data_path="value", frame=frame)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 37
    bpy.context.scene.render.fps = 24
elif mouth_open_static:
    body.data.shape_keys.key_blocks["MouthOpen"].value = 1.0
elif mouth_open_baked:
    keys = body.data.shape_keys.key_blocks
    for basis, opened in zip(keys["Basis"].data, keys["MouthOpen"].data):
        basis.co = opened.co
    keys["MouthOpen"].value = 0.0
    body.data.update()

texture_dir = target.parent / "textures"
texture_dir.mkdir(exist_ok=True)
textures = []
for obj, filename in ((body, "WB-mobile-nearest-color.png"),
                      (face, "WB-forest-spirit-face-closed.png" if face_texture
                       else "WB-forest-spirit-face-atlas.png")):
    for material in obj.data.materials:
        assert material and material.use_nodes
        for node in material.node_tree.nodes:
            if node.type != "TEX_IMAGE" or not node.image:
                continue
            image = node.image
            destination = texture_dir / filename
            if obj is face and face_texture:
                image = bpy.data.images.load(str(face_texture.resolve()), check_existing=True)
                node.image = image
                shutil.copyfile(face_texture, destination)
                image.filepath = str(destination.resolve())
                image.reload()
                assert tuple(image.size) == (1024, 1024)
            else:
                image.filepath_raw = str(destination.resolve())
                image.file_format = "PNG"
                image.save()
            textures.append(str(destination))

bpy.ops.object.select_all(action="DESELECT")
for obj in (arm, body, face):
    obj.hide_set(False)
    obj.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.context.scene.frame_set(1)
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
assert payload.is_file() and payload.stat().st_size > 0
subprocess.run([shutil.which("usdzip") or "usdzip", "-a", payload.name, target.name],
               cwd=target.parent.resolve(), check=True)
assert target.is_file() and target.stat().st_size > 0
report = {
    "source": str(source), "meshes": [body.name, face.name],
    "face_texture": str(face_texture) if face_texture else None,
    "triangles": triangles, "bones": len(arm.data.bones),
    "mouth_motion": mouth_motion,
    "mouth_open_static": mouth_open_static,
    "mouth_open_baked": mouth_open_baked,
    "textures": textures, "usd_export": sorted(result),
    "bytes": target.stat().st_size,
    "status": "realitykit_neutral_review_pending",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("EXPORT_SPLIT_FACE " + json.dumps(report))
