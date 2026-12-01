"""Compare USDZ skeleton bind data before pairing a main pet and motion clip.

Usage: python script/audit-usdz-skeleton-compat.py MAIN.usdz ACTION.usdz REPORT.json
Joint names alone are insufficient when an editable rig changes rest bones.
"""

import ast
import json
import subprocess
import sys
from pathlib import Path


main, action, report_path = map(Path, sys.argv[1:4])


def skeleton(path):
    output = subprocess.run(
        ["usdcat", str(path.resolve())], capture_output=True, text=True, check=True
    ).stdout
    fields = {}
    for line in output.splitlines():
        stripped = line.strip()
        for name, prefix in (
            ("joints", "uniform token[] joints = "),
            ("bind", "uniform matrix4d[] bindTransforms = "),
            ("rest", "uniform matrix4d[] restTransforms = "),
        ):
            if name not in fields and stripped.startswith(prefix):
                fields[name] = ast.literal_eval(stripped[len(prefix):])
    if set(fields) != {"joints", "bind", "rest"}:
        raise ValueError(f"Missing USD skeleton fields in {path}: {set(fields)}")
    if not (len(fields["joints"]) == len(fields["bind"]) == len(fields["rest"])):
        raise ValueError(f"Inconsistent USD skeleton field lengths in {path}")
    return fields


left, right = skeleton(main), skeleton(action)
same_joint_order = left["joints"] == right["joints"]
bind_changes = []
rest_changes = []
max_bind_delta = max_rest_delta = 0.0
if same_joint_order:
    for index, joint in enumerate(left["joints"]):
        bind_delta = max(
            abs(left["bind"][index][row][column]
                - right["bind"][index][row][column])
            for row in range(4) for column in range(4)
        )
        rest_delta = max(
            abs(left["rest"][index][row][column]
                - right["rest"][index][row][column])
            for row in range(4) for column in range(4)
        )
        max_bind_delta = max(max_bind_delta, bind_delta)
        max_rest_delta = max(max_rest_delta, rest_delta)
        if bind_delta > 1e-5:
            bind_changes.append({"joint": joint, "delta": bind_delta})
        if rest_delta > 1e-5:
            rest_changes.append({"joint": joint, "delta": rest_delta})

report = {
    "main": str(main), "action": str(action),
    "joint_count": len(left["joints"]),
    "same_joint_order": same_joint_order,
    "max_bind_element_delta": max_bind_delta,
    "max_rest_element_delta": max_rest_delta,
    "changed_bind_joints": bind_changes,
    "changed_rest_joints": rest_changes,
    # Blender may write action-dependent restTransforms into animation-only
    # packages: an existing, usable v10 walk clip differs here. A bind matrix
    # difference, however, means the motion was exported against another rig.
    "binding_compatible": same_joint_order and not bind_changes,
    "runtime_playback_verified": False,
}
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({"report": str(report_path), "joint_count": report["joint_count"],
                  "same_joint_order": same_joint_order,
                  "changed_bind_joints": len(bind_changes),
                  "changed_rest_joints": len(rest_changes),
                  "binding_compatible": report["binding_compatible"]}))
