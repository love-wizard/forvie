"""Deterministic, sensor-free reference scheduler for companion adventure beats.

This is the shared behavior contract's executable reference. The iOS runtime
must match these decisions before a pet can use live adventure encounters.
"""

import hashlib
import json
import sys
from pathlib import Path


def choose_event(catalog, *, session_id, pet_id, activity, elapsed,
                 beat_index, history=(), phase="moving", foreground=True,
                 safe_to_interrupt=True):
    """Return one eligible event, or None when the current moment is quiet.

    History is a sequence of {"id": event_id, "elapsed": seconds} ordered by
    occurrence. IDs and elapsed seconds are persisted with the outing session.
    """
    rules = catalog["scheduler"]
    if (phase not in {"moving", "paused"} or not foreground or
            not safe_to_interrupt or activity not in {"walk", "run", "hike"} or
            elapsed < rules["first_event_after"] or beat_index < 0):
        return None
    if activity == "run" and phase == "moving" and rules["quiet_while_running"]:
        return None
    if any(entry["elapsed"] > elapsed for entry in history):
        raise ValueError("history cannot come from the future")
    if history:
        since_last = elapsed - history[-1]["elapsed"]
        if since_last < max(rules["min_interval"], rules["global_cooldown"]):
            return None
    if sum(elapsed - entry["elapsed"] < 3600 for entry in history) >= rules["max_events_per_hour"]:
        return None
    recent = {entry["id"] for entry in history[-rules["no_repeat_within"]:]}
    candidates = []
    for event in catalog["events"]:
        if (activity not in event["activities"] or elapsed < event["min_elapsed"] or
                event["id"] in recent):
            continue
        last_same = next((entry for entry in reversed(history)
                          if entry["id"] == event["id"]), None)
        if last_same and elapsed - last_same["elapsed"] < event["cooldown"]:
            continue
        candidates.append(event)
    if not candidates:
        return None
    seed = "|".join((str(session_id), str(pet_id), catalog["version"], str(beat_index)))
    draw = int.from_bytes(hashlib.sha256(seed.encode()).digest()[:8], "big") % sum(
        event["weight"] for event in candidates
    )
    for event in candidates:
        draw -= event["weight"]
        if draw < 0:
            return event
    raise AssertionError("weighted draw did not resolve")


if __name__ == "__main__":
    catalog_path, request_path = map(Path, sys.argv[1:3])
    catalog = json.loads(catalog_path.read_text())
    request = json.loads(request_path.read_text())
    choice = choose_event(catalog, **request)
    print(json.dumps(choice, ensure_ascii=False))
