"""Export one Poly Haven Fern 02 clump for the Godot forest scene."""
import bpy
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
source = BASE / 'apps/godot/WildboundLifeLab/assets/terrain/fern_02/fern_02_1k.gltf'
destination = BASE / 'apps/godot/WildboundLifeLab/assets/terrain/fern-prop.glb'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(source))
fern = bpy.data.objects['fern_02_b']
bpy.ops.object.select_all(action='DESELECT')
fern.select_set(True)
bpy.context.view_layer.objects.active = fern
bpy.ops.export_scene.gltf(filepath=str(destination), export_format='GLB', use_selection=True)
print('SAVED', destination, 'VERTS', len(fern.data.vertices))
