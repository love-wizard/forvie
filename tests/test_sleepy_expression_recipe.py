"""Sleepy candidate preserves prior actions and the planted neutral return."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "art/shared/quadruped-companion-motions-v3.json"
RECIPE = ROOT / "art/shared/quadruped-companion-motions-v4.json"
REPORT = (ROOT / "art/forest01/candidates/expression-sleepy-v1/"
          "forest-spirit-sleepy-split-face-v1.json")
PARITY = (ROOT / "art/forest01/candidates/expression-sleepy-v1/"
          "forest-spirit-sleepy-split-face-v1-parity.json")


def test_sleepy_recipe_preserves_older_clips_and_planted_pose():
    earlier = json.loads(BASE.read_text())
    current = json.loads(RECIPE.read_text())
    assert current["channels"] == earlier["channels"]
    assert current["clips"][:-1] == earlier["clips"]
    clip = current["clips"][-1]
    assert clip["name"] == "Sleepy"
    assert clip["role"] == "planted_loop"
    assert clip["keys"][0][1:] == clip["keys"][-1][1:]
    assert clip["keys"][-1][0] == 91
    assert {"neck_pitch", "head_pitch", "ear_fold"} <= set(clip["fields"])

    report = json.loads(REPORT.read_text())["clips"]["Sleepy"]
    assert report["frames"] == [1, 91]
    assert report["max_paw_drift_m"] == 0
    assert report["loop_error_degrees"] == 0
    assert report["max_rotation_degrees"]["head"] >= 13
    assert report["max_vertex_displacement_m"] >= clip["min_visible_displacement_m"]
    assert all(sample["vertices_below_ground_allowance"] == 0
               for sample in report["samples"].values())

    parity = json.loads(PARITY.read_text())
    assert len(parity["clips"]) == len(earlier["clips"])
    assert all(clip_report["max_rotation_difference_degrees"] == 0
               for clip_report in parity["clips"].values())
    assert parity["new_clips_without_reference"] == ["WB_FS_v1.0_Sleepy"]


def test_sleepy_preview_uses_the_reviewed_clip_and_stays_out_of_release():
    candidate = (ROOT / "art/forest01/candidates/expression-sleepy-v1/usd/"
                 "forest-spirit-sleepy-v1.usdz")
    preview = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritSleepyPreview.usdz"
    assert candidate.read_bytes() == preview.read_bytes()
    project = (ROOT / "apps/ios/project.yml").read_text()
    release_exclusions = project.split("Release:", 1)[1].split("dependencies:", 1)[0]
    assert "ForestSpiritSleepyPreview.usdz" in release_exclusions
    half_source = (ROOT / "art/forest01/candidates/expression-eye-v1/"
                   "half-eye-3d-v3.png")
    half_preview = (ROOT / "apps/ios/WildboundApp/Assets/"
                    "ForestSpiritFaceHalfSleepyPreview.png")
    assert half_source.read_bytes() == half_preview.read_bytes()
    assert "ForestSpiritFaceHalfSleepyPreview.png" in release_exclusions


def test_rejected_breathing_probe_is_isolated_from_reviewed_preview():
    probe_dir = ROOT / "art/forest01/candidates/expression-sleepy-v1"
    probe = json.loads((probe_dir / "sleepy-breathing-v3-recipe.json").read_text())
    reviewed = json.loads(RECIPE.read_text())
    assert probe["clips"][:-1] == reviewed["clips"][:-1]
    assert probe["clips"][-1]["name"] == "Sleepy"
    assert [key[0] for key in probe["clips"][-1]["keys"]] == [
        1, 10, 20, 32, 45, 56, 68, 80, 91
    ]
    assert probe["clips"][-1]["keys"][0][1:] == probe["clips"][-1]["keys"][-1][1:]
    report = json.loads((probe_dir / "forest-spirit-sleepy-split-face-v3.json").read_text())
    assert report["clips"]["Sleepy"]["max_paw_drift_m"] == 0
    assert report["clips"]["Sleepy"]["loop_error_degrees"] == 0


def test_rejected_ear_droop_probes_keep_earlier_clips_and_contact():
    probe_dir = ROOT / "art/forest01/candidates/expression-sleepy-v1"
    reviewed = json.loads(RECIPE.read_text())
    for version, filename, channel in (
        (4, "sleepy-ear-tip-v4-recipe.json", "ear_tip_droop"),
        (5, "sleepy-ear-root-v5-recipe.json", "ear_forward_droop"),
    ):
        probe = json.loads((probe_dir / filename).read_text())
        assert probe["clips"][:-1] == reviewed["clips"][:-1]
        assert channel in probe["channels"]
        clip = probe["clips"][-1]
        assert clip["name"] == "Sleepy"
        assert clip["keys"][0][1:] == clip["keys"][-1][1:]
        report = json.loads((probe_dir / f"forest-spirit-sleepy-split-face-v{version}.json").read_text())
        assert report["clips"]["Sleepy"]["max_paw_drift_m"] == 0
        assert report["clips"]["Sleepy"]["loop_error_degrees"] == 0
