"""Extract sampled UsdSkel joint poses for an isolated RealityKit diagnostic.

Usage: python script/export-usd-joint-poses.py SOURCE.usdz TARGET.json ACTION_NAME
The JSON is a review aid, not a replacement for the editable Blender action.
"""

import json
import math
import re
import subprocess
import sys
from pathlib import Path


source, target = map(Path, sys.argv[1:3])
action_name = sys.argv[3]
stage = subprocess.run(["usdcat", str(source)], check=True, text=True,
                       capture_output=True).stdout
stage_start = re.search(r'(?m)^\s*startTimeCode = (\d+)\s*$', stage)
stage_end = re.search(r'(?m)^\s*endTimeCode = (\d+)\s*$', stage)
time_rate = re.search(r'(?m)^\s*timeCodesPerSecond = ([\d.]+)\s*$', stage)
assert stage_start and stage_end and time_rate
first_frame, last_frame = int(stage_start.group(1)), int(stage_end.group(1))
fps = float(time_rate.group(1))
assert fps > 0
action = re.search(r'def SkelAnimation "' + re.escape(action_name) + r'"\s*\{', stage)
assert action, action_name
stage = stage[action.end():]
joints_match = re.search(r'uniform token\[\] joints = (\[[^\n]+\])', stage)
assert joints_match
joints = json.loads(joints_match.group(1))


def samples(name, width):
    match = re.search(r'\b' + re.escape(name) +
                      r'\.timeSamples = \{\n(.*?)\n\s*\}', stage, re.S)
    assert match, name
    parsed = {}
    for frame, value in re.findall(r'^\s*(\d+): \[(.*)\],?$', match.group(1), re.M):
        vectors = [[float(x.strip()) for x in entry.split(",")]
                   for entry in re.findall(r'\(([^)]+)\)', value)]
        assert len(vectors) == len(joints), (name, frame, len(vectors), len(joints))
        assert all(len(vector) == width and all(math.isfinite(x) for x in vector)
                   for vector in vectors)
        parsed[int(frame)] = vectors
    assert parsed, name
    return parsed


rotations = samples("rotations", 4)
translations = samples("translations", 3)
assert rotations.keys() == translations.keys()
assert len(joints) == 31
assert list(rotations) == list(range(first_frame, last_frame + 1))
assert all(abs(sum(x*x for x in quat) - 1) < 0.001
           for frame in rotations.values() for quat in frame)
output = {
    "source": str(source), "action": action_name, "fps": fps,
    "joints": joints,
    "frames": [
        {"frame": frame, "rotationsWXYZ": rotations[frame],
         "translationsXYZ": translations[frame]}
        for frame in sorted(rotations)
    ],
    "status": "diagnostic_only",
}
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(output, separators=(",", ":")) + "\n")
print(f"EXPORTED_USD_POSES frames={len(rotations)} joints={len(joints)} bytes={target.stat().st_size}")
