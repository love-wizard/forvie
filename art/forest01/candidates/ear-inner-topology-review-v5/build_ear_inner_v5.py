"""Retarget seven visible baked-color fragments in the v4 ear candidate.

The source is the packed, editable v4 mother. Keep this an isolated review
asset until front/side RealityKit playback and device inspection pass.
"""

import bmesh
import bpy
import hashlib
import json
import sys
from pathlib import Path
from mathutils import Vector


args = sys.argv[sys.argv.index("--") + 1 :]
if len(args) < 3:
    raise SystemExit("usage: blender -b --python build_ear_inner_v5.py -- V4.blend V5.blend REVIEW_PREFIX [--no-render]")
source_path, output_blend, review_prefix = map(Path, args[:3])
render_views = "--no-render" not in args[3:]
output_blend.parent.mkdir(parents=True, exist_ok=True)
review_prefix.parent.mkdir(parents=True, exist_ok=True)
source_sha256 = hashlib.sha256(source_path.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source_path.resolve()))
scene = bpy.context.scene
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
face_panel = bpy.data.objects["WB_FS_continuous_face_panel"]
armature = next(o for o in bpy.data.objects if o.type == "ARMATURE")
assert len(body.data.polygons) == 14663
assert len(body.data.vertices) == 7315
assert len(face_panel.data.polygons) == 236
assert len(armature.data.bones) == 31
normal_transfer = next(m for m in body.modifiers if m.type == "DATA_TRANSFER")
assert normal_transfer.vertex_group == "OriginalBodyOnlyNormals"

# Face IDs come from the v4 front-render ray report. These UV islands are
# distinct from the 64-face island already compressed in v4. Seven selected
# triangles caused the bright slivers around the three white leaf ornaments.
# The peach sample was selected from the same ear atlas, then checked in four
# fixed views. Keep intentional white base decoration untouched.
affected_faces = (233, 235, 237, 238, 7226, 7253, 7268)
peach_uv = (0.525, 0.344)
uv_data = body.data.uv_layers.active.data
original_uv = {}
for index in affected_faces:
    polygon = body.data.polygons[index]
    previous = [tuple(uv_data[li].uv) for li in polygon.loop_indices]
    assert any(abs(u - peach_uv[0]) > 0.01 or abs(v - peach_uv[1]) > 0.01
               for u, v in previous), (index, previous)
    original_uv[str(index)] = previous
    for li in polygon.loop_indices:
        uv_data[li].uv = peach_uv
body.data.update()

# The v4 leaf triangles render in Cycles because its material is two-sided,
# but 84/96 face normals point away from the front camera. RealityKit culls
# those backs: the first v5 phone probe showed only scattered light shards.
# Reverse only the appended 96 leaf faces, preserving the original body and
# all Shape Key coordinates. Their material UVs move with each loop.
old_body_faces = [tuple(p.vertices) for p in body.data.polygons[:14567]]
old_shape_keys = {
    key.name: [tuple(point.co) for point in key.data]
    for key in body.data.shape_keys.key_blocks
}
mesh = bmesh.new()
mesh.from_mesh(body.data)
mesh.faces.ensure_lookup_table()
bmesh.ops.reverse_faces(mesh, faces=[mesh.faces[i] for i in range(14567, 14663)])
mesh.to_mesh(body.data)
mesh.free()
body.data.update()
assert [tuple(p.vertices) for p in body.data.polygons[:14567]] == old_body_faces
assert {
    key.name: [tuple(point.co) for point in key.data]
    for key in body.data.shape_keys.key_blocks
} == old_shape_keys
front = Vector((0.8, 0, 0.16)).normalized()
leaf_front_faces = sum(p.normal.dot(front) > 0 for p in body.data.polygons[14567:14663])
assert leaf_front_faces >= 80, leaf_front_faces

report = {
    "source": str(source_path), "source_sha256": source_sha256,
    "target": str(output_blend), "affected_faces": list(affected_faces),
    "peach_uv": list(peach_uv), "original_uv": original_uv,
    "candidate_triangles": len(body.data.polygons) + len(face_panel.data.polygons),
    "bones": len(armature.data.bones),
    "normal_transfer_group": normal_transfer.vertex_group,
    "leaf_faces_reversed": 96,
    "leaf_front_faces_after": leaf_front_faces,
    "shape_keys_preserved": True,
    "status": "offline_visual_candidate_phone_unverified",
}
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output_blend.resolve()))
output_blend.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("EAR_INNER_V5 " + json.dumps({k: report[k] for k in
                                     ("affected_faces", "candidate_triangles", "bones", "status")}),
      flush=True)

if render_views:
    target = Vector((0.26, 0.07, 0.35))
    camera = scene.camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.62
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("ear review world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.8
    light_data = bpy.data.lights.new("ear key", "AREA")
    light = bpy.data.objects.new("ear key", light_data)
    scene.collection.objects.link(light)
    light.location = (1.2, -1, 1.4)
    light_data.energy = 300
    light_data.size = 2
    for name, offset in (
        ("front", (0.8, 0, 0.16)),
        ("threequarter", (0.68, -0.424, 0.16)),
        ("side", (0.08, -0.8, 0.12)),
        ("back", (-0.7, 0.35, 0.16)),
    ):
        camera.location = target + Vector(offset)
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(review_prefix.with_name(review_prefix.name + "-" + name + ".png").resolve())
        bpy.ops.render.render(write_still=True)
