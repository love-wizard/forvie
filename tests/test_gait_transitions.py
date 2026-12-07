"""Check editable walk transitions meet the loop and floor contact gates."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "art/forest01/candidates/locomotion-v1"


def test_walk_start_and_stop_join_the_same_gait_with_planted_contacts():
    reports = {}
    for kind, action in (("start", "WalkStart_v2"), ("stop", "WalkStop_v2")):
        stem = DIR / f"walk-transition-v2-{kind}"
        assert stem.with_suffix(".blend").is_file()
        report = json.loads(stem.with_suffix(".json").read_text())
        reports[kind] = report
        assert report["action"] == action
        assert report["frames"] == [1, 49]
        assert 0.039 <= report["planned_root_advance_m"] <= 0.041
        assert report["gait_target_seam_m"] < 0.001
        assert report["gait_mesh_seam_m"] < 0.002
        assert report["neutral_ankle_error_m"] < 0.001
        assert report["max_ankle_error_m"] < 0.002
        assert report["lowest_mesh_z_m"] >= -0.515
        assert set(report["grounded_paw_travel_m"]) == {
            "front_l", "front_r", "hind_l", "hind_r"
        }
        contact = json.loads((DIR / f"walk-transition-v2-{kind}-contact.json").read_text())
        rejected = json.loads((DIR / f"walk-transition-v1-{kind}-contact.json").read_text())
        assert contact["kind"] == kind
        assert contact["with_ramp"]["rms_stance_speed_mps"] < 0.002
        assert max(contact["with_ramp"]["stance_travel_m"].values()) < 0.001
        assert contact["with_ramp"]["rms_stance_speed_mps"] < (
            rejected["with_ramp"]["rms_stance_speed_mps"] / 10
        )
    assert reports["start"]["source"] == reports["stop"]["source"]


def test_brisk_walk_candidate_has_matched_transitions_and_quarter_review(tmp_path):
    profile = json.loads((ROOT / "art/forest01/walk-gait-profile-v4.json").read_text())
    loop = json.loads((DIR / "walk-loop-v7-flex.json").read_text())
    loop_contact = json.loads((DIR / "walk-loop-v7-flex-contact.json").read_text())
    assert profile["transition_version"] == 3
    assert profile["frames"] == 37
    assert loop["max_ankle_error_m"] < 0.002
    assert loop_contact["solved_root_speed_mps"] > 0.1
    assert loop_contact["with_travel"]["rms_stance_speed_mps"] < 0.001

    for kind in ("start", "stop"):
        stem = DIR / f"walk-transition-v3-{kind}"
        assert stem.with_suffix(".blend").is_file()
        report = json.loads(stem.with_suffix(".json").read_text())
        contact = json.loads((DIR / f"walk-transition-v3-{kind}-contact.json").read_text())
        assert report["action"] == f"Walk{kind.title()}_v3"
        assert report["source"] == "art/forest01/candidates/locomotion-v1/walk-loop-v7-flex.blend"
        assert report["frames"] == [1, 37]
        assert report["gait_target_seam_m"] < 0.001
        assert report["gait_mesh_seam_m"] < 0.002
        assert report["max_ankle_error_m"] < 0.002
        assert contact["with_ramp"]["rms_stance_speed_mps"] < 0.001
        assert max(contact["with_ramp"]["stance_travel_m"].values()) < 0.001

    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    rebuilt = tmp_path / "rebuilt-walk-transition"
    result = subprocess.run([
        blender, "-b", "--python-exit-code", "1", "--python",
        str(ROOT / "script/build-gait-transitions.py"), "--",
        "art/forest01/candidates/locomotion-v1/walk-loop-v7-flex.blend",
        "art/forest01/walk-gait-profile-v4.json", str(rebuilt),
    ], capture_output=True, text=True, cwd=ROOT, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    for kind in ("start", "stop"):
        actual = json.loads((tmp_path / f"rebuilt-walk-transition-{kind}.json").read_text())
        expected = json.loads((DIR / f"walk-transition-v3-{kind}.json").read_text())
        for field in ("action", "frames", "gait_target_seam_m", "gait_mesh_seam_m",
                      "max_ankle_error_m", "lowest_mesh_z_m"):
            assert actual[field] == expected[field]

    output = tmp_path / "quarter"
    result = subprocess.run([
        blender, "-b", "--python-exit-code", "1", "--python",
        str(ROOT / "script/render-travel-gait-review.py"), "--",
        "art/forest01/candidates/locomotion-v1/walk-transition-v3-start.blend",
        "art/forest01/walk-gait-profile-v4.json",
        "art/forest01/candidates/locomotion-v1/walk-loop-v7-flex-contact.json",
        str(output), "--transition=start", "--view=threequarter",
    ], capture_output=True, text=True, cwd=ROOT, timeout=100)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "view=threequarter" in result.stdout
    assert len(list(tmp_path.glob("quarter-*.png"))) == 37
