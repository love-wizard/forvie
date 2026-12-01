import importlib.util
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "script/select_ios_test_simulator.py"
SPEC = importlib.util.spec_from_file_location("select_ios_test_simulator", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_prefers_same_phone_class_as_local_ui_validation():
    data = {"devices": {
        "com.apple.CoreSimulator.SimRuntime.iOS-26-4": [
            {"name": "iPhone 17 Pro", "udid": "pro", "isAvailable": True},
            {"name": "iPhone 17", "udid": "base", "isAvailable": True},
        ]
    }}
    assert MODULE.select_simulator(data) == "base"


def test_project_isolated_device_wins_and_unavailable_devices_are_skipped():
    data = {"devices": {
        "iOS-26-5": [
            {"name": "Wildbound Test iPhone", "udid": "offline", "isAvailable": False},
            {"name": "iPhone 17", "udid": "base", "isAvailable": True},
            {"name": "Wildbound Test iPhone", "udid": "isolated", "isAvailable": True},
        ]
    }}
    assert MODULE.select_simulator(data) == "isolated"


def test_no_available_ios_device_fails_clearly():
    with pytest.raises(ValueError, match="no available iOS simulator"):
        MODULE.select_simulator({"devices": {"watchOS-11": [
            {"name": "Apple Watch", "udid": "watch", "isAvailable": True}
        ]}})
