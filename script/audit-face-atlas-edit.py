"""Check that a candidate face atlas edits only explicitly permitted pixels.

Usage: python script/audit-face-atlas-edit.py BASE.png EDIT.png REPORT.json \
       --allow-rect left,top,right,bottom [--allow-rect ...]

Coordinates use PNG top-left origin; right and bottom are exclusive.
This checks UV registration, not expression quality on the 3D character.
"""

import argparse
import json
from pathlib import Path

from PIL import Image


def audit(base_path: Path, edit_path: Path, rectangles: list[tuple[int, ...]]) -> dict:
    with Image.open(base_path) as image:
        base = image.convert("RGBA")
    with Image.open(edit_path) as image:
        edit = image.convert("RGBA")
    report = {
        "base": str(base_path), "edit": str(edit_path),
        "base_size": list(base.size), "edit_size": list(edit.size),
        "allowed_rectangles": [list(rect) for rect in rectangles],
        "size_matches": base.size == edit.size,
    }
    if base.size != edit.size:
        report.update(status="rejected", reason="atlas_dimensions_changed")
        return report
    width, height = base.size
    for rect in rectangles:
        if len(rect) != 4 or not (0 <= rect[0] < rect[2] <= width and
                                   0 <= rect[1] < rect[3] <= height):
            raise ValueError(f"Invalid allowed rectangle: {rect}")

    changed_inside = changed_outside = alpha_changed = 0
    first_outside = None
    for index, (before, after) in enumerate(zip(base.getdata(), edit.getdata())):
        if before == after:
            continue
        x, y = index % width, index // width
        if before[3] != after[3]:
            alpha_changed += 1
        if any(left <= x < right and top <= y < bottom
               for left, top, right, bottom in rectangles):
            changed_inside += 1
        else:
            changed_outside += 1
            if first_outside is None:
                first_outside = [x, y]
    report.update(
        changed_inside=changed_inside,
        changed_outside=changed_outside,
        alpha_changed=alpha_changed,
        first_outside=first_outside,
        status="passed" if changed_inside > 0 and changed_outside == 0 and
                           alpha_changed == 0 else "rejected",
    )
    if report["status"] == "rejected":
        report["reason"] = ("alpha_changed" if alpha_changed else
                            "pixels_outside_allowed_area" if changed_outside else
                            "no_expression_change")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("edit", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--allow-rect", action="append", required=True,
                        help="left,top,right,bottom in source PNG pixels")
    args = parser.parse_args()
    rectangles = [tuple(int(value) for value in item.split(","))
                  for item in args.allow_rect]
    report = audit(args.base, args.edit, rectangles)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print("FACE_ATLAS_EDIT_AUDIT " + json.dumps(report))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
