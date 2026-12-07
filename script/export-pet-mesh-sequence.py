"""Bake selected action frames into independent static meshes in one USDZ.

Blender usage: blender -b --python script/export-pet-mesh-sequence.py -- \
    SOURCE.blend TARGET.usdz FRAME[,FRAME...]

This is a renderer diagnostic until sustained phone playback and memory pass.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import bpy


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 3:
        raise SystemExit("expected SOURCE.blend TARGET.usdz FRAME[,FRAME...]")
    source, target = map(Path, args[:2])
    frames = [int(value) for value in args[2].split(",")]
    if not frames or len(frames) != len(set(frames)):
        raise ValueError("frame list must be nonempty and unique")

    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
    scene = bpy.context.scene
    if any(frame < scene.frame_start or frame > scene.frame_end for frame in frames):
        raise ValueError("frame outside source action range")
    source_mesh = next(
        obj for obj in bpy.data.objects
        if obj.type == "MESH" and any(mod.type == "ARMATURE" for mod in obj.modifiers)
    )
    armature = next(mod.object for mod in source_mesh.modifiers if mod.type == "ARMATURE")
    if not armature.animation_data or not armature.animation_data.action:
        raise ValueError("source armature has no active action")

    target.parent.mkdir(parents=True, exist_ok=True)
    texture_dir = target.parent / "textures"
    texture_dir.mkdir(exist_ok=True)
    for image in bpy.data.images:
        if image.source != "FILE" or not image.users:
            continue
        source_texture = Path(bpy.path.abspath(image.filepath))
        if not source_texture.is_file():
            raise FileNotFoundError(source_texture)
        bundled_texture = texture_dir / source_texture.name
        if source_texture.resolve() != bundled_texture.resolve():
            shutil.copy2(source_texture, bundled_texture)
    bpy.ops.object.select_all(action="DESELECT")
    baked = []
    for frame in frames:
        scene.frame_set(frame)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = source_mesh.evaluated_get(depsgraph)
        static_mesh = bpy.data.meshes.new_from_object(
            evaluated, preserve_all_data_layers=True, depsgraph=depsgraph
        )
        static = bpy.data.objects.new(f"PetFrame_{frame:03d}", static_mesh)
        scene.collection.objects.link(static)
        static.matrix_world = source_mesh.matrix_world.copy()
        static.select_set(True)
        baked.append(static)

    payload = target.with_suffix(".usdc")
    first = baked[0].data.vertices
    max_displacements = [
        max((vertex.co - first[index].co).length
            for index, vertex in enumerate(obj.data.vertices))
        for obj in baked
    ]
    result = bpy.ops.wm.usd_export(
        filepath=str(payload.resolve()),
        selected_objects_only=True,
        export_animation=False,
        export_armatures=False,
        export_shapekeys=False,
        export_uvmaps=True,
        export_materials=True,
        generate_preview_surface=True,
        export_textures_mode="NEW",
    )
    subprocess.run(
        [shutil.which("usdzip") or "usdzip", "-a", payload.name, target.name],
        cwd=target.parent.resolve(), check=True,
    )
    report = {
        "source": str(source.resolve()),
        "action": armature.animation_data.action.name,
        "frames": frames,
        "mesh_names": [obj.name for obj in baked],
        "vertices_per_frame": [len(obj.data.vertices) for obj in baked],
        "triangles_per_frame": [sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in baked],
        "max_displacement_from_first_m": max_displacements,
        "usd_result": sorted(result),
        "usdz_bytes": target.stat().st_size,
        "status": "static_mesh_sequence_diagnostic_only",
    }
    target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print("MESH_SEQUENCE " + json.dumps(report))


if __name__ == "__main__":
    main()
