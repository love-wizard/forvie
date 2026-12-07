"""The adventure contract must stay reusable and honest about missing clips."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "adventure_framework", ROOT / "script/validate-adventure-framework.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
schedule_spec = importlib.util.spec_from_file_location(
    "adventure_scheduler", ROOT / "script/adventure-event-scheduler.py"
)
scheduler = importlib.util.module_from_spec(schedule_spec)
schedule_spec.loader.exec_module(scheduler)
CATALOG = json.loads((ROOT / "art/shared/adventure-behavior-v1.json").read_text())
ADAPTER = json.loads((ROOT / "art/forest01/adventure-motion-map-v1.json").read_text())


def test_ios_event_catalog_matches_shared_contract():
    bundled = json.loads((ROOT / "apps/ios/WildboundApp/Assets/AdventureBehavior.json").read_text())
    assert bundled == CATALOG


def test_encounter_copy_must_mark_both_languages_as_imagined():
    catalog = copy.deepcopy(CATALOG)
    catalog["events"][0]["line_en"] = "I can hear something in the leaves."
    with pytest.raises(AssertionError):
        module.validate(catalog, ADAPTER)
    catalog = copy.deepcopy(CATALOG)
    del catalog["events"][0]["fiction_en"]
    with pytest.raises((AssertionError, KeyError)):
        module.validate(catalog, ADAPTER)


def test_catalog_has_complete_roles_and_three_activity_event_pool():
    report = module.validate(CATALOG, ADAPTER)
    assert report["motion_roles"] == 30
    assert report["events"] >= 8
    assert {"walk_loop", "run_loop", "blink", "rest"} <= set(report["required_unready"])
    assert report["ready_roles"] >= 9
    assert ADAPTER["roles"]["startle"] == {
        "clip": None, "status": "visual_rejected"
    }


def test_unready_or_rejected_clip_cannot_be_marked_available():
    adapter = copy.deepcopy(ADAPTER)
    adapter["roles"]["walk_loop"]["status"] = "device_ready"
    with pytest.raises(AssertionError):
        module.validate(CATALOG, adapter)


def test_event_must_resolve_to_shared_motion_role():
    catalog = copy.deepcopy(CATALOG)
    catalog["events"][0]["motion"] = "forest_only_magic"
    with pytest.raises(AssertionError):
        module.validate(catalog, ADAPTER)


def test_fallback_graph_cannot_cycle():
    catalog = copy.deepcopy(CATALOG)
    catalog["motion_roles"]["idle"]["fallback"] = "attend"
    with pytest.raises(AssertionError):
        module.validate(catalog, ADAPTER)


def choose(**kwargs):
    return scheduler.choose_event(
        CATALOG, session_id="outing-1", pet_id="pet-1", activity="walk",
        elapsed=900, beat_index=0, **kwargs
    )


def test_event_selection_is_reproducible_and_uses_activity_pool():
    first = choose()
    assert first == choose()
    assert first["id"] == "moss_trail"  # Cross-platform scheduler fixture.
    assert first["id"] in {event["id"] for event in CATALOG["events"]
                           if "walk" in event["activities"]}
    assert scheduler.choose_event(
        CATALOG, session_id="outing-1", pet_id="pet-1", activity="run",
        elapsed=900, beat_index=0, phase="moving"
    ) is None
    paused_run = scheduler.choose_event(
        CATALOG, session_id="outing-1", pet_id="pet-1", activity="run",
        elapsed=900, beat_index=0, phase="paused"
    )
    assert paused_run is not None and "run" in paused_run["activities"]


def test_scheduler_respects_cooldown_repeat_and_interruption():
    first = choose()
    history = [{"id": first["id"], "elapsed": 900}]
    assert scheduler.choose_event(
        CATALOG, session_id="outing-1", pet_id="pet-1", activity="walk",
        elapsed=1000, beat_index=1, history=history
    ) is None
    later = scheduler.choose_event(
        CATALOG, session_id="outing-1", pet_id="pet-1", activity="walk",
        elapsed=1500, beat_index=1, history=history
    )
    assert later is not None and later["id"] != first["id"]
    assert choose(safe_to_interrupt=False) is None
    assert choose(foreground=False) is None
