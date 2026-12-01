"""Check editable walk transitions meet the loop and floor contact gates."""

import json
from pathlib import Path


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
