"""Copy a source pet's skin weights onto the split, editable face atlas.

Every split triangle is matched to an original triangle by rest coordinates.
This keeps the atlas and face material while restoring source deformation.
Pass --adopt-rig to replace the atlas armature data with a source whose bone
rest positions changed while the mesh's rest triangles stayed identical.
"""

import json
import sys
from pathlib import Path

import bpy


shipped, atlas, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
adopt_rig = "--adopt-rig" in sys.argv[sys.argv.index("--") + 4:]
bpy.ops.wm.open_mainfile(filepath=str(shipped.resolve()))
source_arm = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
source_armature_data_name = source_arm.data.name
source = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
group_names = [group.name for group in source.vertex_groups]
weights = [
    {group_names[item.group]: item.weight for item in vertex.groups}
    for vertex in source.data.vertices
]
positions = [tuple(vertex.co) for vertex in source.data.vertices]
triangles = [tuple(polygon.vertices) for polygon in source.data.polygons]
rest = {bone.name: bone.matrix_local.copy() for bone in source_arm.data.bones}
source_signature = {}
for polygon in source.data.polygons:
    signature = tuple(sorted(positions[index] for index in polygon.vertices))
    assert signature not in source_signature, "Shipped mesh has duplicate triangles"
    source_signature[signature] = polygon.index

bpy.ops.wm.open_mainfile(filepath=str(atlas.resolve()))
arm = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
if adopt_rig:
    with bpy.data.libraries.load(str(shipped.resolve()), link=False) as (available, loaded):
        assert source_armature_data_name in available.armatures
        loaded.armatures = [source_armature_data_name]
    replacement = loaded.armatures[0]
    assert replacement is not None
    arm.data = replacement
assert set(rest) == {bone.name for bone in arm.data.bones}
assert all(max(abs(rest[bone.name][i][j] - bone.matrix_local[i][j])
               for i in range(4) for j in range(4)) < 1e-7
           for bone in arm.data.bones), "Atlas rig changed its bind pose"
original = bpy.data.objects["WB_FS_original_face_normal_source"]
assert [tuple(polygon.vertices) for polygon in original.data.polygons] == triangles
assert [tuple(vertex.co) for vertex in original.data.vertices] == positions

matched = set()
mapped_vertices = {}
for name in ("WB_FS_v1.0_continuous_mobile_probe", "WB_FS_continuous_face_panel"):
    obj = bpy.data.objects[name]
    mapping = {}
    for polygon in obj.data.polygons:
        triangle = tuple(sorted(tuple(obj.data.vertices[index].co)
                                for index in polygon.vertices))
        source_index = source_signature[triangle]
        assert source_index not in matched, "Split meshes duplicate a triangle"
        matched.add(source_index)
        source_polygon = triangles[source_index]
        original_by_position = {positions[index]: index for index in source_polygon}
        assert len(original_by_position) == 3
        for index in polygon.vertices:
            original_index = original_by_position[tuple(obj.data.vertices[index].co)]
            assert index not in mapping or mapping[index] == original_index
            mapping[index] = original_index
    assert len(mapping) == len(obj.data.vertices), "Unmapped split vertex"
    before = [
        {obj.vertex_groups[item.group].name: item.weight for item in vertex.groups}
        for vertex in obj.data.vertices
    ]
    changed = sum(any(abs(previous.get(group, 0) - weights[source_index].get(group, 0)) > 1e-6
                      for group in set(previous) | set(weights[source_index]))
                  for previous, source_index in zip(before,
                                                     (mapping[i] for i in range(len(mapping)))))
    for group in list(obj.vertex_groups):
        obj.vertex_groups.remove(group)
    groups = {name: obj.vertex_groups.new(name=name) for name in group_names}
    for vertex_index, source_index in mapping.items():
        for group, weight in weights[source_index].items():
            groups[group].add([vertex_index], weight, "REPLACE")
    mapped_vertices[name] = {"vertices": len(mapping), "changed": changed}

assert len(matched) == len(triangles) == 14_958
assert sum(value["vertices"] for value in mapped_vertices.values()) == 7_383
output.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
report = {
    "shipped": str(shipped), "atlas": str(atlas),
    "adopted_source_rig": adopt_rig,
    "matched_triangles": len(matched), "bones": len(rest),
    "meshes": mapped_vertices,
    "status": "neutral_and_deformation_review_pending",
}
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("ALIGN_FACE_ATLAS_SKIN " + json.dumps(report))
