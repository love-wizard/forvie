"""Verify the hand-polished Forest Spirit walk and stretch candidates."""

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "art/forest01/candidates/unimate-probe-2026-11-30"
SOURCE = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-recipe-actions-v7-earfix-face.blend"


def run_blender(script, *arguments):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    result = subprocess.run(
        [blender, "-b", "--python", str(PROBE / script), "--",
         *map(str, arguments)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Traceback" not in result.stderr, result.stdout + result.stderr


@pytest.mark.parametrize("motion", ["stretch", "walk"])
def test_hand_polished_motion_bakes_without_losing_paw_contact(tmp_path, motion):
    editable = tmp_path / f"{motion}.blend"
    baked = tmp_path / f"{motion}-baked.blend"
    run_blender(f"build_{motion}_probe.py", SOURCE, editable)
    assert editable.exists()
    build = json.loads(editable.with_name(editable.stem + "-motion.json").read_text())
    assert build["bones"] == 31
    if motion == "stretch":
        assert build["samples"]["1"]["head_world_z_m"] - build["samples"]["22"]["head_world_z_m"] > 0.1
        assert build["max_ankle_error_all_frames_m"] < 0.003
        assert build["lowest_mesh_z_all_frames_m"] >= -0.515
    else:
        assert build["root_advance_m"] == pytest.approx(0.1, abs=1e-4)
        assert build["max_ankle_error_m"] < 0.005
        assert build["relative_pose_seam_m"] < 0.002
    run_blender(f"bake_{motion}.py", editable, baked)
    assert baked.exists()
    report = json.loads(baked.with_name(baked.stem + "-motion.json").read_text())
    assert report["bones"] == 31
    assert report["remaining_constraints"] == 0
    assert report["max_ankle_bake_difference_m"] < 0.002
    assert report["max_mesh_bake_difference_m"] < 0.002
    assert report["lowest_mesh_z_m"] >= -0.515


@pytest.mark.parametrize("motion", ["stretch", "walk"])
def test_internal_usdz_has_native_joint_order(motion):
    usdcat = shutil.which("usdcat")
    usdchecker = shutil.which("usdchecker")
    if not usdcat or not usdchecker:
        pytest.skip("USD command-line tools are unavailable")

    def usd_text(path):
        text = subprocess.run([usdcat, str(path)], capture_output=True,
                              text=True, check=True, timeout=30).stdout
        return text

    def joints(text):
        match = re.search(r"uniform token\[\] joints = (\[[^\]]+\])", text)
        assert match
        return ast.literal_eval(match.group(1))

    candidate = PROBE / f"{motion}-v2-baked.usdz"
    shipped = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
    candidate_text = usd_text(candidate)
    assert len(joints(candidate_text)) == 31
    assert joints(candidate_text) == joints(usd_text(shipped))
    assert "def SkelAnimation" in candidate_text
    assert "rotations.timeSamples" in candidate_text
    assert "translations.timeSamples" in candidate_text
    result = subprocess.run([usdchecker, "--arkit", str(candidate)],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0 and "Success!" in result.stdout


def test_visual_first_stretch_preserves_contacts_and_fixes_hind_sole(tmp_path):
    editable = tmp_path / "stretch-v3.blend"
    run_blender("build_stretch_v3.py", SOURCE, editable)
    report = json.loads(editable.with_name("stretch-v3-motion.json").read_text())
    assert report["corrected_sole_vertices"] > 0
    assert report["front_paw_extension_m"] >= 0.2
    assert report["samples"]["1"]["head_world_z_m"] - report["samples"]["22"]["head_world_z_m"] > 0.15
    assert report["max_ankle_error_all_frames_m"] < 0.003
    assert report["lowest_mesh_z_all_frames_m"] >= -0.515

    renderer = PROBE / "render_motion_review.py"
    blender = shutil.which("blender")
    result = subprocess.run(
        [blender, "-b", "--python", str(renderer), "--", str(editable),
         str(tmp_path / "review"), "--frames", "1,22", "--floor-z", "-0.508"],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "review-threequarter-001.png").stat().st_size > 1000
    assert (tmp_path / "review-threequarter-022.png").stat().st_size > 1000
