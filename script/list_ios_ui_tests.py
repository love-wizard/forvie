#!/usr/bin/env python3
"""List XCTest identifiers for the repository's UI test target."""

import re
import sys
from pathlib import Path


CLASS = re.compile(r"^\s*(?:final\s+)?class\s+(\w+)\s*:\s*XCTestCase\b", re.M)
METHOD = re.compile(r"^\s*func\s+(test\w+)\s*\(", re.M)


def list_ui_tests(source_dir: Path, target: str = "WildboundUITests") -> list[str]:
    identifiers = []
    for source in sorted(source_dir.glob("*.swift")):
        text = source.read_text()
        classes = list(CLASS.finditer(text))
        for index, match in enumerate(classes):
            end = classes[index + 1].start() if index + 1 < len(classes) else len(text)
            for method in METHOD.finditer(text, match.end(), end):
                identifiers.append(f"{target}/{match.group(1)}/{method.group(1)}")
    if not identifiers:
        raise ValueError(f"No XCTest UI methods found in {source_dir}")
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Duplicate XCTest UI method identifiers")
    return sorted(identifiers)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: list_ios_ui_tests.py SOURCE_DIR")
    print("\n".join(list_ui_tests(Path(sys.argv[1]))))
