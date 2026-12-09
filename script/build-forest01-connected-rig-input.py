"""Export a connected, front-facing Forest 01 rigging reference.

Run with Blender: blender -b --python script/build-forest01-connected-rig-input.py
This is an untextured reference for evaluating an external rig. It is not an
animation mother asset or a replacement for the textured iOS character.
"""

from math import pi
from pathlib import Path
import sys

import bpy


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-autorig-geometry-v1.obj"
DEFAULT_OUTPUT = ROOT / "art/forest01/candidates/locomotion-v1/connected-rig-input-v1.glb"


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    output = Path(args[0]).resolve() if args else DEFAULT_OUTPUT
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    # The source OBJ stores the same coordinates as the mobile mesh. This
    # import axis pair restores its upright Blender pose before GLB export.
    bpy.ops.wm.obj_import(filepath=str(SOURCE), forward_axis="Y", up_axis="Z")
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if len(meshes) != 1:
        raise RuntimeError(f"expected one mesh, got {len(meshes)}")
    obj = meshes[0]
    if (len(obj.data.vertices), len(obj.data.polygons)) != (7323, 14958):
        raise RuntimeError("Forest 01 source geometry changed; inspect before export")
    # Flat face normals would make glTF duplicate every corner and destroy the
    # single connected mesh even though the OBJ's vertex indices are welded.
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    obj.name = "Forest01_Connected_Rig_Input"
    # Forest 01's head points along Blender +X. Meshy expects glTF +Z front,
    # which corresponds to Blender -Y when reimported.
    obj.rotation_euler.z = -pi / 2
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(output), export_format="GLB", use_selection=True, export_apply=True
    )
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
