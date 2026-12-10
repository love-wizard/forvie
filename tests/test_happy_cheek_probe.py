"""Check the editable three-surface HappyCheek probe without claiming visual approval."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/expression-mouth-v1"
SOURCE = CASE / "review-panel-smile-facing-bold-v1/mouth-panel-smile-facing-bold.blend"


def blender(script, *args):
    result = subprocess.run(
        [shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
         str(CASE / script), "--", *map(str, args)],
        capture_output=True, text=True, timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def image(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def test_happy_cheek_matches_split_face_seams_and_preserves_neutral(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    candidate = tmp_path / "happy-cheek.blend"
    blender("build_happy_cheek_probe.py", SOURCE, candidate)
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert report["shape_key"] == "HappyCheek"
    assert report["triangles"] == 14_958
    assert report["bones"] == 31
    assert report["rest_positions_unchanged"]
    assert report["matching_seam_max_error_m"] < 1e-5
    assert all(count > 0 for count in report["vertices_changed"].values())
    assert .005 < report["max_displacement_m"] < .010
    assert report["status"] == "visual_candidate_only"

    baseline, review = tmp_path / "baseline", tmp_path / "review"
    blender("render_mouth_open.py", SOURCE, baseline, "--key", "HappyCheek",
            "--neutral-only")
    blender("render_mouth_open.py", candidate, review, "--key", "HappyCheek")
    for view, box in (("front", (170, 390, 570, 610)),
                      ("side", (330, 390, 570, 620))):
        source = image(baseline / f"happycheek-{view}-neutral.png")
        neutral = image(review / f"happycheek-{view}-neutral.png")
        peak = image(review / f"happycheek-{view}-open.png")
        assert np.abs(source - neutral).mean() < .01
        left, top, right, bottom = box
        assert np.abs(neutral[top:bottom, left:right] -
                      peak[top:bottom, left:right]).mean() > 1

    closed = tmp_path / "closed-control"
    blender("render_mouth_open.py", candidate, closed, "--key", "HappyCheek",
            "--neutral-only", "--face-texture",
            ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritFaceClosed.png",
            "--mouth-texture",
            CASE / "review-panel-smile-facing-bold-v1/mouth-panel-neutral-atlas-v2.png")
    open_face = image(review / "happycheek-front-neutral.png")
    closed_face = image(closed / "happycheek-front-neutral.png")
    assert np.abs(open_face[290:470, 180:555] - closed_face[290:470, 180:555]).mean() > 1
    assert np.abs(open_face[485:585, 300:500] - closed_face[485:585, 300:500]).mean() > .1


def test_profile_puff_probe_keeps_neutral_and_matching_seams(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    candidate = tmp_path / "profile-puff.blend"
    blender("build_happy_cheek_eye_probe.py", SOURCE, candidate,
            "--profile-puff")
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert report["profile_puff"] is True
    assert report["rest_positions_unchanged"]
    assert report["matching_seam_max_error_m"] < 1e-5
    assert report["triangles"] == 14_958 and report["bones"] == 31
    assert .025 < report["max_displacement_m"] < .04
