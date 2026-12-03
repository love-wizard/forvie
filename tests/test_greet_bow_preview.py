"""GreetBow remains a grounded, isolated Debug candidate until visual approval."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/interaction-greet-bow-v1"


def test_greet_bow_source_and_binding_are_consistent():
    recipe = json.loads((CASE / "greet-bow-recipe-v1.json").read_text())["clips"][0]
    report = json.loads((CASE / "greet-bow-v1.json").read_text())["clips"]["GreetBow"]
    binding = json.loads((CASE / "greet-bow-v1-bind.json").read_text())
    assert recipe["name"] == "GreetBow"
    assert recipe["keys"][0][1:] == recipe["keys"][-1][1:]
    assert report["frames"] == [1, 76]
    assert report["max_paw_drift_m"] < .002
    assert report["loop_error_degrees"] < .05
    assert all(sample["vertices_below_ground_allowance"] == 0
               for sample in report["samples"].values())
    assert binding["binding_compatible"]
    assert binding["changed_bind_joints"] == []


def test_greet_bow_preview_is_exact_candidate_and_excluded_from_release():
    candidate = CASE / "greet-bow-v1.usdz"
    preview = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritGreetBowPreview.usdz"
    assert candidate.read_bytes() == preview.read_bytes()
    project = (ROOT / "apps/ios/project.yml").read_text()
    release = project.split("Release:", 1)[1].split("dependencies:", 1)[0]
    assert "ForestSpiritGreetBowPreview.usdz" in release
