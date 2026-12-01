"""Mirrored gaze reactions must stay grounded and return to neutral."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / "art/shared/quadruped-companion-motions-v2.json"
REPORT = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-lookback-v2.json"


def test_lookback_pair_is_mirrored_and_closes():
    recipe = json.loads(RECIPE.read_text())
    clips = {clip["name"]: clip for clip in recipe["clips"]}
    left, right = clips["LookBackLeft"], clips["LookBackRight"]
    assert left["fields"] == right["fields"]
    assert left["review_frames"] == right["review_frames"]
    assert left["keys"][0] == right["keys"][0]
    assert left["keys"][-1] == right["keys"][-1]
    assert left["keys"][0][1:] == [0] * (len(left["fields"]))
    for left_key, right_key in zip(left["keys"], right["keys"]):
        assert left_key[0] == right_key[0]
        for field, lhs, rhs in zip(left["fields"], left_key[1:], right_key[1:]):
            assert lhs == rhs if field == "head_pitch" else lhs == -rhs

    report = json.loads(REPORT.read_text())["clips"]
    for name in ("LookBackLeft", "LookBackRight"):
        assert report[name]["loop_error_degrees"] == 0
        assert report[name]["max_paw_drift_m"] == 0
        assert report[name]["max_vertex_displacement_m"] >= 0.035
        assert report[name]["max_rotation_degrees"]["head"] >= 29
        assert report[name]["max_rotation_degrees"]["neck"] >= 13
