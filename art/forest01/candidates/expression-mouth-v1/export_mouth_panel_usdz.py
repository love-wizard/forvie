"""Export a three-material skinned Forest Spirit for simulator review only."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import bpy


source, target = map(Path, sys.argv[sys.argv.index("--") + 1:][:2])
connected_face = "--connected-face" in sys.argv
assert target.suffix == ".usdz"
target.parent.mkdir(parents=True, exist_ok=True)
payload = target.with_suffix(".usdc")
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
arm = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
mesh_names = (
    "WB_FS_v1.0_continuous_mobile_probe",
    "WB_FS_continuous_face_panel",
    "WB_FS_mouth_surface_panel_candidate",
)
meshes = [bpy.data.objects[mesh_names[0]]] if connected_face else [
    bpy.data.objects[name] for name in mesh_names]
triangles = sum(len(polygon.vertices) - 2 for obj in meshes
                for polygon in obj.data.polygons)
assert triangles == 14_958 and len(arm.data.bones) == 31
texture_dir = target.parent / "textures"
texture_dir.mkdir(exist_ok=True)
texture_names = ("WB-mobile-nearest-color.png", "WB-forest-spirit-face-atlas.png",
                 "WB-forest-spirit-mouth-panel.png")
textures = []
materials = list(meshes[0].data.materials) if connected_face else [
    obj.data.materials[0] for obj in meshes]
assert len(materials) == len(texture_names)
for material, filename in zip(materials, texture_names):
    assert material.use_nodes
    images = [node.image for node in material.node_tree.nodes
              if node.type == "TEX_IMAGE" and node.image]
    assert len(images) == 1, (material.name, len(images))
    # Body and the extracted mouth can share one Blender Image datablock.
    # Give each material its own export copy so setting the second filepath
    # cannot silently rewrite the first material's USD texture reference.
    image = images[0].copy()
    image.name = filename
    for node in material.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image is images[0]:
            node.image = image
    destination = texture_dir / filename
    existing = Path(bpy.path.abspath(image.filepath)) if image.filepath else None
    if existing and existing.is_file():
        shutil.copyfile(existing, destination)
        image.filepath = str(destination.resolve())
        image.reload()
    else:
        image.filepath_raw = str(destination.resolve())
        image.file_format = "PNG"
        image.save()
    textures.append(str(destination))

bpy.ops.object.select_all(action="DESELECT")
for obj in (arm, *meshes):
    obj.hide_set(False)
    obj.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.context.scene.frame_set(1)
result = bpy.ops.wm.usd_export(
    filepath=str(payload.resolve()), selected_objects_only=True,
    export_animation=True, export_armatures=True, export_shapekeys=True,
    export_uvmaps=True, export_materials=True, generate_preview_surface=True,
    export_textures_mode="NEW",
)
assert payload.is_file() and payload.stat().st_size > 0
subprocess.run([shutil.which("usdzip") or "usdzip", "-a", payload.name, target.name],
               cwd=target.parent.resolve(), check=True)
assert target.is_file() and target.stat().st_size > 0
report = {
    "source": str(source), "meshes": [obj.name for obj in meshes],
    "connected_face": connected_face,
    "triangles": triangles, "bones": len(arm.data.bones), "textures": textures,
    "usd_export": sorted(result), "bytes": target.stat().st_size,
    "status": "simulator_review_pending",
}
target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("EXPORT_MOUTH_PANEL " + json.dumps(report))
