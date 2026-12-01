"""A moving preview must compensate the in-place walk's stance-foot travel."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "art/forest01/walk-gait-profile-v3.json"
REPORT = ROOT / "art/forest01/candidates/locomotion-v1/walk-loop-v6-contact.json"


def test_walk_contact_speed_is_derived_from_all_four_stance_paws():
    profile = json.loads(PROFILE.read_text())
    report = json.loads(REPORT.read_text())
    assert report["action"] == profile["action"]
    assert report["fps"] == profile["fps"]
    assert report["frames"] == profile["frames"]
    assert set(report["with_travel"]["stance_intervals"]) == {
        limb["name"] for limb in profile["limbs"]
    }
    assert all(count >= 30 for count in report["with_travel"]["stance_intervals"].values())
    assert 0.04 < report["solved_root_speed_mps"] < 0.06
    assert report["with_travel"]["rms_stance_speed_mps"] < 0.001
    assert report["with_travel"]["max_stance_speed_mps"] < 0.002
    assert report["with_travel"]["rms_stance_speed_mps"] < (
        report["stationary"]["rms_stance_speed_mps"] / 100
    )
    assert all(distance < 0.0003 for distance in
               report["with_travel"]["stance_travel_m"].values())
