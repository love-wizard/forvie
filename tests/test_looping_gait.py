"""A new species can tune gait data without breaking the native foot cycle."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v9-earfix-visible.blend"
CHEST_SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
PROFILE = ROOT / "art/forest01/walk-gait-profile-v1.json"
REFINED_PROFILE = ROOT / "art/forest01/walk-gait-profile-v2.json"
CHEST_PROFILE = ROOT / "art/forest01/walk-gait-profile-v3.json"
SCRIPT = ROOT / "script/build-looping-gait.py"
BAKER = ROOT / "script/bake-pet-action.py"
RENDERER = ROOT / "script/render-blend-action-review.py"
CHEST_AUDIT = ROOT / "script/audit-walk-chest.py"


def run(blender, source, profile, output):
    return subprocess.run([blender, "-b", "--python", str(SCRIPT), "--",
                           str(source), str(profile), str(output)],
                          capture_output=True, text=True, timeout=120)


@pytest.mark.parametrize("source, profile_path, expected_action", [
    (SOURCE, PROFILE, "WB_FS_v1.0_WalkLoop_baked"),
    (SOURCE, REFINED_PROFILE, "WB_FS_v1.0_WalkLoop_v5_baked"),
    (CHEST_SOURCE, CHEST_PROFILE, "WB_FS_v1.0_WalkLoop_v6_baked"),
])
def test_walk_loop_closes_and_each_paw_lifts(tmp_path, source, profile_path,
                                             expected_action):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "walk-loop.blend"
    result = run(blender, source, profile_path, output)
    assert output.exists(), result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["frames"] == [1, 49]
    assert report["root_advance_m"] == 0
    assert report["loop_seam_m"] <= 0.001
    assert report["mesh_loop_seam_m"] <= 0.002
    assert report["max_ankle_error_m"] <= 0.002
    assert all(0.035 <= value <= 0.05 for value in report["max_lift_m"].values())
    assert report["lowest_mesh_z_m"] >= -0.515
    if profile_path == CHEST_PROFILE:
        chest_report = tmp_path / "chest-report.json"
        audited = subprocess.run(
            [blender, "-b", "--python", str(CHEST_AUDIT), "--",
             str(output), str(profile_path), str(chest_report)],
            capture_output=True, text=True, timeout=120
        )
        assert chest_report.exists(), audited.stdout + audited.stderr
        chest = json.loads(chest_report.read_text())
        assert chest["region_vertices"] >= 500
        assert chest["chest_world_excursion_m"] < 0.010
        assert chest["chest_skin_distortion_m"] < 0.010

    baked = tmp_path / "walk-baked.blend"
    bake_result = subprocess.run(
        [blender, "-b", "--python", str(BAKER), "--", str(output),
         str(profile_path), str(baked)], capture_output=True, text=True, timeout=120
    )
    assert baked.exists(), bake_result.stdout + bake_result.stderr
    bake_report = json.loads(baked.with_suffix(".json").read_text())
    assert bake_report["action"] == expected_action
    assert bake_report["remaining_constraints"] == 0
    assert bake_report["max_mesh_bake_difference_m"] <= 0.001

    review_prefix = tmp_path / "review"
    rendered = subprocess.run(
        [blender, "-b", "--python", str(RENDERER), "--", str(baked),
         str(review_prefix), "--frames", "25", "--floor-z", "-0.512",
         "--size", "256", "--view", "side"],
        capture_output=True, text=True, timeout=120
    )
    frame = tmp_path / "review-side-025.png"
    assert frame.exists(), rendered.stdout + rendered.stderr
    assert frame.stat().st_size > 20_000


def test_gait_rejects_unreachable_contact_profile(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    profile = json.loads(PROFILE.read_text())
    profile["body_bob_m"] = 0.005
    profile_path = tmp_path / "bad-gait.json"
    profile_path.write_text(json.dumps(profile))
    output = tmp_path / "bad-gait.blend"
    result = run(blender, SOURCE, profile_path, output)
    assert not output.exists()
    assert "max_ankle_error_m" in result.stderr
