"""Extract one CC0 Poly Haven moss rock as a small reusable Godot prop."""

from pathlib import Path
import bpy

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / "apps/godot/WildboundLifeLab/assets/terrain/rock_moss_set_01/rock_moss_set_01_2k.gltf"
TARGET = BASE / "apps/godot/WildboundLifeLab/assets/terrain/moss-rock-prop.glb"

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
rock = bpy.data.objects.get("rock_moss_set_01_rock03")
assert rock is not None and rock.type == "MESH"
for obj in list(bpy.data.objects):
    if obj != rock:
        bpy.data.objects.remove(obj, do_unlink=True)
rock.location = (0, 0, 0)
rock.name = "Moss rock"
bpy.ops.export_scene.gltf(filepath=str(TARGET), export_format="GLB", export_apply=False)
print("SAVED", TARGET)
