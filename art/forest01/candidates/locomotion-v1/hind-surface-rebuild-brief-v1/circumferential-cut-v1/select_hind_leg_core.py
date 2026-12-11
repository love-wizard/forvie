"""Select the complete near hind leg below its hip on the exact v13 mother.

The existing visible outer-leg face manifest supplies a connected seed. A
spatial collar limits the flood before it reaches torso, leaves or the far leg.
Save a magenta material preview and a face/boundary manifest; do not cut here.

Usage: blender -b --python-exit-code 1 --python this_file --
       SOURCE.blend visible-outer-leg-r6.json OUTPUT.blend
"""

import bpy
import bmesh
import hashlib
import json
import sys
from pathlib import Path


source, seed_path, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
body = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
mesh = body.data
seed = set(json.loads(seed_path.read_text())["face_ids"])
assert len(mesh.polygons) == 14722 and len(seed) == 269

# These bounds are specific to the accepted Forest Spirit v13 mesh. They
# capture the leg below the haunch while excluding tail leaves and far-side
# skin. The connected component with the most overlap with the visible lower
# leg seed is the candidate; other fragments inside the box stay untouched.
bounds = {"x": (-0.15, 0.06), "y": (-0.16, 0.02), "z": (-0.51, -0.18)}
bm = bmesh.new()
bm.from_mesh(mesh)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()


def in_bounds(face):
    center = face.calc_center_median()
    return all(bounds[axis][0] < center[index] < bounds[axis][1]
               for index, axis in enumerate(("x", "y", "z")))


eligible = {face for face in bm.faces if in_bounds(face)}
remaining = eligible.copy()
components = []
while remaining:
    start = remaining.pop()
    component = {start}
    stack = [start]
    while stack:
        face = stack.pop()
        for edge in face.edges:
            for neighbor in edge.link_faces:
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    component.add(neighbor)
                    stack.append(neighbor)
    components.append(component)

lower_seed = {index for index in seed
              if bm.faces[index].calc_center_median().z < bounds["z"][1]}
selected = max(components,
               key=lambda group: len({face.index for face in group} & lower_seed))
ids = sorted(face.index for face in selected)
boundary_edges = [edge for edge in bm.edges if len(edge.link_faces) == 2 and
                  sum(face in selected for face in edge.link_faces) == 1]
boundary_vertices = sorted({vertex.index for edge in boundary_edges for vertex in edge.verts})
assert len(ids) == 296 and len(boundary_edges) == len(boundary_vertices) == 24
assert len(set(ids) & lower_seed) == len(lower_seed) == 212

material = bpy.data.materials.new("Hind leg full-core selection magenta")
material.diffuse_color = (0.9, 0.05, 0.72, 1)
material.use_nodes = True
shader = material.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value = material.diffuse_color
mesh.materials.append(material)
diagnostic_material = len(mesh.materials) - 1
for face in selected:
    face.material_index = diagnostic_material

report = {
    "source": str(source),
    "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    "mesh": body.name,
    "seed": str(seed_path),
    "bounds": bounds,
    "eligible_components": len(components),
    "face_count": len(ids),
    "face_ids": ids,
    "lower_seed_overlap": len(set(ids) & lower_seed),
    "boundary_edges": len(boundary_edges),
    "boundary_vertices": [
        {"index": index,
         "xyz": [round(value, 6) for value in bm.verts[index].co]}
        for index in boundary_vertices
    ],
    "status": "visual_selection_review_required",
}
bm.to_mesh(mesh)
bm.free()
mesh.update()
output.parent.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("HIND_CORE_SELECTION " + json.dumps({
    key: value for key, value in report.items()
    if key not in ("face_ids", "boundary_vertices")
}))
