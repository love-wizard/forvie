"""Keep mouth placement diagnostics reproducible without promoting the probe."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
CASE = ROOT / "art/forest01/candidates/expression-mouth-v1"


def run_blender(script, *args):
    return subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
        str(CASE / script), "--", *map(str, args),
    ], capture_output=True, text=True)


def test_visible_mouth_landmarks_render_two_camera_views(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    result = run_blender("render_mouth_landmarks.py", SOURCE, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    front, side = (tmp_path / "landmarks-front.png", tmp_path / "landmarks-side.png")
    assert front.stat().st_size > 1000 and side.stat().st_size > 1000
    assert front.read_bytes() != side.read_bytes()


def test_connected_mouth_band_stays_a_visual_candidate(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "mouth-band.blend"
    result = run_blender("build_mouth_band.py", SOURCE, target)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["original_triangles"] == 14958
    assert report["triangles"] > 15000
    assert report["band_faces"] > 0
    assert report["max_lower_band_displacement_m"] > 0.015
    assert report["shape_keys"] == ["Basis", "Breathe", "MouthOpen"]
    assert report["bones"] == 31
    assert report["status"] == "visual_candidate_only"
