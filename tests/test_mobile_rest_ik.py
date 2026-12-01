"""Structural guardrails for the Forest Spirit's rejected grounded-rest probe."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "art/forest01/candidates"


def test_mobile_rest_probe_preserves_rig_and_returns_to_standing(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "rest-ik.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "probe_mobile_rest_ik.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"),
         str(target), "0.12"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["triangles"] == 14_958
    assert set(report["feet"]) == {"front_l", "front_r", "hind_l", "hind_r"}
    frames = report["measurements"]
    assert frames["1"]["root_world_z"] == frames["91"]["root_world_z"]
    assert frames["31"]["root_world_z"] < frames["1"]["root_world_z"] - 0.10
    assert max(frames["31"]["ankle_error_m"].values()) < 0.0001
    # The current skin penetrates the floor: contact targets alone cannot
    # qualify this as a finished sleep action.
    assert frames["31"]["mesh_vertices_below_ground"] > 0
    assert report["status"] == "visual_probe_only"

    sit_target = tmp_path / "sit-ik.blend"
    sit_result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "probe_mobile_rest_ik.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"),
         str(sit_target), "0.12", "sit"],
        capture_output=True, text=True, timeout=120,
    )
    assert sit_result.returncode == 0, sit_result.stdout + sit_result.stderr
    sit = json.loads(sit_target.with_suffix(".json").read_text())
    assert sit["posture"] == "sit"
    assert sit["measurements"]["31"]["mesh_vertices_below_ground"] < (
        frames["31"]["mesh_vertices_below_ground"]
    )
    assert max(sit["measurements"]["31"]["ankle_error_m"].values()) < 0.0001
    assert sit["measurements"]["91"]["root_world_z"] == frames["91"]["root_world_z"]

    folded_target = tmp_path / "sit-fold-ik.blend"
    folded_result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "probe_mobile_rest_ik.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"),
         str(folded_target), "0.12", "sit_fold"],
        capture_output=True, text=True, timeout=120,
    )
    assert folded_result.returncode == 0, folded_result.stdout + folded_result.stderr
    folded = json.loads(folded_target.with_suffix(".json").read_text())
    assert folded["posture"] == "sit_fold"
    # This candidate cannot hold its front contact after the pelvis rotates.
    errors = folded["measurements"]["31"]["ankle_error_m"]
    assert min(errors["front_l"], errors["front_r"]) > 0.02
    assert max(errors["hind_l"], errors["hind_r"]) < 0.0001
    assert folded["status"] == "visual_probe_only"
