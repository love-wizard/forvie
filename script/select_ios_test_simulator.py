"""Select a stable iPhone simulator for UI tests from simctl JSON."""

from __future__ import annotations

import json
import sys


def select_simulator(data: dict) -> str:
    devices = [
        device
        for runtime, group in data["devices"].items()
        if "iOS" in runtime
        for device in group
        if device.get("isAvailable")
    ]
    for name in ("Wildbound Test iPhone", "iPhone 17"):
        match = next((device for device in devices if device.get("name") == name), None)
        if match is not None:
            return match["udid"]
    if not devices:
        raise ValueError("no available iOS simulator")
    return devices[0]["udid"]


def main() -> int:
    try:
        print(select_simulator(json.load(sys.stdin)))
    except (KeyError, ValueError) as error:
        print(f"Cannot select iOS test simulator: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
