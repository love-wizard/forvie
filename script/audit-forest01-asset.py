"""Inspect a Forest 01 GLB before promoting it into the Godot demo.

Usage: blender -b --python script/audit-forest01-asset.py -- model.glb [report.json]
"""

import json
import sys
from pathlib import Path

import bpy


REQUIRED_ACTIONS = {"Idle", "Look", "Nod", "Shake", "Groom", "TurnHop", "Held"}
FACE_CONTROLS = {
    "blink": {"blink", "blinkleft", "blinkright", "eyeclosed", "eyeblinkleft", "eyeblinkright"},
    "mouth": {"mouthopen", "jawopen", "openmouth"},
    "smile": {"smile", "mouthsmile", "happy"},
    "surprise": {"surprise", "surprised", "eyeswide"},
    "tongue": {"tongueout", "tongue", "tongueextend"},
}


def connected_components(mesh):
    parent = list(range(len(mesh.vertices)))
    size = [1] * len(parent)

    def root(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for polygon in mesh.polygons:
        first = root(polygon.vertices[0])
        for index in polygon.vertices[1:]:
            other = root(index)
            if first != other:
                if size[first] < size[other]:
                    first, other = other, first
                parent[other] = first
                size[first] += size[other]
    return sorted((size[index] for index in range(len(parent)) if parent[index] == index), reverse=True)


def inspect(path):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action)
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    vertices = sum(len(obj.data.vertices) for obj in meshes)
    triangles = sum(sum(len(poly.vertices) - 2 for poly in obj.data.polygons) for obj in meshes)
    components = [component for obj in meshes for component in connected_components(obj.data)]
    shape_keys = sorted({key.name for obj in meshes if obj.data.shape_keys
                         for key in obj.data.shape_keys.key_blocks if key.name != "Basis"})
    bones = sorted({bone.name for arm in armatures for bone in arm.data.bones})
    actions = sorted({action.name for action in bpy.data.actions})
    normalized_shapes = {"".join(char for char in name.lower() if char.isalnum()) for name in shape_keys}
    normalized_bones = {"".join(char for char in name.lower() if char.isalnum()) for name in bones}
    controls = {name: bool(aliases & (normalized_shapes | normalized_bones))
                for name, aliases in FACE_CONTROLS.items()}
    # Exporters use both FrontLPaw and footL0-style names. This is a structural
    # hint only; the pose review must still confirm each paw works independently.
    has_paws = sum("paw" in bone or "foot" in bone for bone in normalized_bones) >= 4
    report = {
        "asset": path.name,
        "vertices": vertices,
        "triangles": triangles,
        "mesh_components": len(components),
        "largest_component_fraction": round(max(components, default=0) / max(vertices, 1), 4),
        "bones": bones,
        "shape_keys": shape_keys,
        "actions": actions,
        "missing_actions": sorted(REQUIRED_ACTIONS - set(actions)),
        "face_controls": controls,
        "four_paw_controls": has_paws,
        "ready_for_expression_and_groom_review": (
            len(components) <= 100 and
            max(components, default=0) / max(vertices, 1) >= 0.5 and
            all(controls.values()) and has_paws and
            REQUIRED_ACTIONS <= set(actions)
        ),
    }
    return report


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not 1 <= len(args) <= 2:
        raise SystemExit("Usage: blender -b --python script/audit-forest01-asset.py -- model.glb [report.json]")
    path = Path(args[0]).resolve()
    if not path.is_file():
        raise SystemExit(f"Model not found: {path}")
    report = inspect(path)
    output = json.dumps(report, ensure_ascii=False, indent=2)
    print(output, flush=True)
    if len(args) == 2:
        Path(args[1]).write_text(output + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
