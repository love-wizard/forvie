"""Validate the shared adventure contract and one species' motion adapter."""

import json
import sys
from pathlib import Path


def validate(catalog, adapter):
    assert catalog["schema"] == adapter["schema"] == 1
    phases = catalog["phases"]
    assert set(phases) == {"home", "departing", "moving", "paused",
                           "encounter", "returning"}
    assert all(set(targets) <= set(phases) and targets for targets in phases.values())
    assert "departing" in phases["home"] and "home" in phases["returning"]
    roles = catalog["motion_roles"]
    assert set(roles) == set(adapter["roles"])
    assert roles["idle"]["fallback"] is None
    assert all(role["kind"] in {"loop", "one_shot", "overlay"}
               and role["exit"] in roles
               and (role["fallback"] is None or role["fallback"] in roles)
               for role in roles.values())
    for name in roles:
        seen = set()
        current = name
        while current is not None:
            assert current not in seen, f"fallback cycle at {name}"
            seen.add(current)
            current = roles[current]["fallback"]
    for name, binding in adapter["roles"].items():
        assert binding["status"] in {"planned", "visual_rejected",
                                     "simulator_ready", "device_ready"}, name
        assert bool(binding["clip"]) == (binding["status"] in {
            "simulator_ready", "device_ready"
        }), name
    schedule = catalog["scheduler"]
    assert schedule["first_event_after"] >= 0
    assert schedule["min_interval"] >= schedule["global_cooldown"] > 0
    assert 0 < schedule["max_events_per_hour"] <= 6
    assert schedule["no_repeat_within"] >= 1
    assert schedule["quiet_while_running"] is True
    assert schedule["foreground_only_visuals"] is True
    activities = {"walk", "run", "hike"}
    events = catalog["events"]
    ids = [event["id"] for event in events]
    assert len(ids) == len(set(ids)) and len(ids) >= 6
    assert set.union(*(set(event["activities"]) for event in events)) == activities
    for event in events:
        assert event["weight"] > 0 and event["min_elapsed"] >= schedule["first_event_after"]
        assert event["cooldown"] >= schedule["global_cooldown"]
        assert set(event["activities"]) <= activities and event["activities"]
        assert event["motion"] in roles
        assert all(event[key].strip() for key in
                   ("line_zh", "line_en", "fiction_zh", "fiction_en"))
        assert "想象" in event["line_zh"] and "想象" in event["fiction_zh"]
        assert "imagin" in event["line_en"].lower()
        assert "imagin" in event["fiction_en"].lower()
    return {"species": adapter["species"], "motion_roles": len(roles),
            "events": len(events),
            "ready_roles": sum(binding["clip"] is not None
                               for binding in adapter["roles"].values()),
            "required_unready": [name for name, role in roles.items()
                                 if role["required"] and
                                 adapter["roles"][name]["clip"] is None]}


if __name__ == "__main__":
    catalog_path, adapter_path = map(Path, sys.argv[1:3])
    report = validate(json.loads(catalog_path.read_text()),
                      json.loads(adapter_path.read_text()))
    print("ADVENTURE_FRAMEWORK " + json.dumps(report, ensure_ascii=False))
