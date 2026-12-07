"""Copy named Blender Actions onto a chosen pet mesh/rig without changing it.

Usage: blender --python-exit-code 1 -b --python merge-pet-actions-onto-rig.py -- \
       ACTION_LIBRARY.blend RIG_WITH_APPROVED_MESH.blend OUTPUT.blend Nod,LiftIn

This keeps the published action curves while evaluating them on the current
production mesh/weights before a rest-bone migration.
"""

import json
import sys
from pathlib import Path

import bpy


library, target_rig, output = map(Path, sys.argv[sys.argv.index("--") + 1:][:3])
clips = sys.argv[sys.argv.index("--") + 4].split(",")
names = [f"WB_FS_v1.0_{clip}" for clip in clips]
assert clips and len(set(names)) == len(names)
bpy.ops.wm.open_mainfile(filepath=str(target_rig.resolve()))
arm = bpy.data.objects["WB_FS_TRELLIS_deformation_probe"]
mesh = bpy.data.objects["WB_FS_v1.0_continuous_mobile_probe"]
# The approved face-panel mother moves a small set of vertices into a second
# skinned mesh; both the unsplit and split-face bodies are valid action hosts.
assert len(arm.data.bones) == 31 and len(mesh.data.vertices) >= 7_000
assert all(name not in bpy.data.actions for name in names), names
with bpy.data.libraries.load(str(library.resolve())) as (source, destination):
    assert all(name in source.actions for name in names)
    destination.actions = list(names)
for name in names:
    bpy.data.actions[name].use_fake_user = True
report = {
    "action_library": str(library), "target_rig": str(target_rig),
    "bones": len(arm.data.bones), "vertices": len(mesh.data.vertices),
    "actions": {name: list(bpy.data.actions[name].frame_range) for name in names},
    "status": "editable_action_library_candidate",
}
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
print("MERGED_ACTIONS " + json.dumps(report))
