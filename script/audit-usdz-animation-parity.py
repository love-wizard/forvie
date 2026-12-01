"""Compare USDZ SkelAnimation data independent of USD prim serialization order.

Usage: python script/audit-usdz-animation-parity.py SHIPPED.usdz REBUILT.usdz REPORT.json
Archive hashes can differ solely because Blender emits proxy prims in a new order.
"""

import ast
import json
import subprocess
import sys
from pathlib import Path


shipped, rebuilt, output = map(Path, sys.argv[1:4])


def animation_fields(path):
    text = subprocess.run(["usdcat", str(path.resolve())], capture_output=True,
                          text=True, check=True).stdout
    marker = 'def SkelAnimation "'
    start = text.find(marker)
    if start < 0:
        raise ValueError(f"No SkelAnimation prim in {path}")
    open_brace = text.index("{", start)
    depth = 0
    close_brace = None
    for index in range(open_brace, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                close_brace = index
                break
    if close_brace is None:
        raise ValueError(f"Unclosed SkelAnimation prim in {path}")
    block = text[open_brace + 1:close_brace]
    fields = {}
    lines = iter(block.splitlines())
    for line in lines:
        stripped = line.strip()
        if " = " not in stripped:
            continue
        name, value = stripped.split(" = ", 1)
        field = name.split()[-1]
        if field not in {"joints", "rotations", "rotations.timeSamples",
                         "scales", "scales.timeSamples", "translations",
                         "translations.timeSamples"}:
            continue
        if value == "{":
            parts = [value]
            for continuation in lines:
                parts.append(continuation.strip())
                if continuation.strip() == "}":
                    break
            value = "\n".join(parts)
        fields[field] = ast.literal_eval(value)
    if "joints" not in fields or not any(key.endswith("timeSamples") for key in fields):
        raise ValueError(f"Incomplete SkelAnimation fields in {path}: {set(fields)}")
    return fields


left, right = animation_fields(shipped), animation_fields(rebuilt)
missing_fields = sorted(set(left) ^ set(right))
structural_differences = []
max_numeric_delta = 0.0
worst_path = None


def compare(a, b, path):
    global max_numeric_delta, worst_path
    if type(a) is not type(b):
        structural_differences.append(f"{path}: type {type(a).__name__} vs {type(b).__name__}")
    elif isinstance(a, dict):
        if a.keys() != b.keys():
            structural_differences.append(f"{path}: sample keys differ")
        else:
            for key in a:
                compare(a[key], b[key], f"{path}.{key}")
    elif isinstance(a, (list, tuple)):
        if len(a) != len(b):
            structural_differences.append(f"{path}: length {len(a)} vs {len(b)}")
        else:
            for index, (left_value, right_value) in enumerate(zip(a, b)):
                compare(left_value, right_value, f"{path}[{index}]")
    elif isinstance(a, (int, float)):
        delta = abs(a - b)
        if delta > max_numeric_delta:
            max_numeric_delta, worst_path = delta, path
    elif a != b:
        structural_differences.append(f"{path}: value differs")


for field in set(left) & set(right):
    compare(left[field], right[field], field)

report = {
    "shipped": str(shipped), "rebuilt": str(rebuilt),
    "joint_count": len(left["joints"]),
    "missing_fields": missing_fields,
    "structural_differences": structural_differences[:20],
    "max_numeric_delta": max_numeric_delta,
    "worst_path": worst_path,
    "animation_identical": not missing_fields and not structural_differences
    and max_numeric_delta <= 1e-6,
}
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({"report": str(output), "joint_count": report["joint_count"],
                  "animation_identical": report["animation_identical"],
                  "max_numeric_delta": max_numeric_delta,
                  "structural_difference_count": len(structural_differences)}))
