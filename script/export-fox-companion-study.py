"""Export the Forest 01 fox candidate and attached geometry for Godot review."""

from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/fox-base/fox-forest-study.blend"
DEST = ROOT / "apps/godot/WildboundLifeLab/assets/models/fox-forest-study.glb"

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene = bpy.context.scene

# glTF does not carry Blender's procedural color study. Restore the embedded
# source texture on the exported copy; Godot applies an equivalent review shader.
for material in bpy.data.materials:
    if not material.name.startswith("Fox_Material"):
        continue
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    base = next(n for n in nodes if n.type == "TEX_IMAGE" and n.image and "base_color" in n.image.name)
    principled = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    links.new(base.outputs["Color"], principled.inputs["Base Color"])

bpy.ops.object.select_all(action="DESELECT")
for obj in scene.objects:
    if obj.type in {"MESH", "ARMATURE"}:
        obj.select_set(True)

DEST.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(DEST),
    export_format="GLB",
    use_selection=True,
    export_animations=True,
    export_skins=True,
)
print("EXPORTED", DEST)
