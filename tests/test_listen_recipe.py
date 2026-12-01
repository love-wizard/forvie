"""Listening stays on the shared rig without changing earlier motion recipes."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "art/shared/quadruped-companion-motions-v2.json"
RECIPE = ROOT / "art/shared/quadruped-companion-motions-v3.json"
REPORT = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-listen-recipe-v3.json"


def test_listen_recipe_is_planted_visible_and_closes():
    earlier = json.loads(BASE.read_text())
    current = json.loads(RECIPE.read_text())
    assert current["channels"] == earlier["channels"]
    assert current["clips"][:-1] == earlier["clips"]
    clip = current["clips"][-1]
    assert clip["name"] == "Listen"
    assert clip["role"] == "planted_loop"
    assert clip["keys"][0][1:] == clip["keys"][-1][1:]
    assert len(clip["review_frames"]) >= 3
    report = json.loads(REPORT.read_text())["clips"]["Listen"]
    assert report["max_paw_drift_m"] == 0
    assert report["loop_error_degrees"] == 0
    assert report["max_vertex_displacement_m"] >= clip["min_visible_displacement_m"]
    assert report["max_rotation_degrees"]["head"] >= 10
    assert all(sample["vertices_below_ground_allowance"] == 0
               for sample in report["samples"].values())
