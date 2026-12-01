"""Compare two Blender action libraries on the same pet rig, frame by frame.

Usage: blender -b --python script/compare-pet-motions.py -- \
       compiled.blend reference.blend profile.json output.json
"""

import json
import math
import sys
from pathlib import Path

import bpy


compiled_path, reference_path, profile_path, output_path = map(
    Path, sys.argv[sys.argv.index("--") + 1:]
)
profile = json.loads(profile_path.read_text())
bpy.ops.wm.open_mainfile(filepath=str(compiled_path.resolve()))
scene = bpy.context.scene
arm = bpy.data.objects[profile["armature"]]
compiled_report = json.loads(compiled_path.with_suffix(".json").read_text())
names = tuple(clip["action"] for clip in compiled_report["clips"].values())
assert names and all(name.startswith(profile["asset_prefix"] + "_")
                     for name in names)
def sample(action, frames):
    arm.animation_data_create()
    arm.animation_data.action = None
    for bone in arm.pose.bones:
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.location = (0, 0, 0)
    arm.animation_data.action = action
    result = {}
    for frame in frames:
        scene.frame_set(frame)
        result[frame] = {bone.name: bone.rotation_quaternion.copy()
                         for bone in arm.pose.bones}
    return result


frame_ranges = {}
compiled_samples = {}
for name in names:
    action = bpy.data.actions[name]
    first, last = map(int, action.frame_range)
    frame_ranges[name] = (first, last)
    compiled_samples[name] = sample(action, list(range(first, last + 1)))

with bpy.data.libraries.load(str(reference_path.resolve()), link=False) as (available, loaded):
    comparable = tuple(name for name in names if name in available.actions)
    assert comparable
    loaded.actions = list(comparable)
reference = dict(zip(comparable, loaded.actions))
assert all(reference.values())


report = {"compiled": str(compiled_path), "reference": str(reference_path),
          "clips": {}, "new_clips_without_reference": sorted(set(names) - set(comparable)),
          "status": "parity_pass_existing_actions_only" if len(comparable) < len(names)
                    else "parity_pass"}
for name in comparable:
    first, last = frame_ranges[name]
    assert tuple(map(int, reference[name].frame_range)) == (first, last)
    frames = list(range(first, last + 1))
    actual = compiled_samples[name]
    expected = sample(reference[name], frames)
    maximum = (0.0, None, None)
    for frame in frames:
        for bone in actual[frame]:
            degrees = math.degrees(actual[frame][bone].rotation_difference(
                expected[frame][bone]
            ).angle)
            if degrees > maximum[0]:
                maximum = (degrees, frame, bone)
    report["clips"][name] = {
        "frames_compared": len(frames),
        "max_rotation_difference_degrees": round(maximum[0], 8),
        "worst_frame": maximum[1], "worst_bone": maximum[2],
    }
    assert maximum[0] < 0.05, (name, maximum)

output_path.write_text(json.dumps(report, indent=2) + "\n")
print("PET_MOTION_PARITY " + json.dumps(report))
