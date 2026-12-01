"""Verify the chosen expression surface before editing Forest Spirit textures."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_nose_and_mouth_land_on_different_materials(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    report_path = tmp_path / "facial-ownership.json"
    run = subprocess.run([
        blender, "--python-exit-code", "1", "-b", "--python",
        str(ROOT / "script/audit-pet-facial-landmarks.py"), "--",
        str(ROOT / "art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend"),
        str(ROOT / "art/forest01/facial-landmarks-v1.json"), str(report_path),
    ], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    landmarks = json.loads(report_path.read_text())["landmarks"]
    assert landmarks["nose_front"]["mesh"] == "WB_FS_continuous_face_panel"
    for name in ("mouth_upper", "mouth_lower", "mouth_left_corner", "mouth_right_corner"):
        assert landmarks[name]["mesh"] == "WB_FS_v1.0_continuous_mobile_probe"
        assert landmarks[name]["uv"] is not None
    # The current body atlas crosses a UV seam through the mouth region.
    # A single painted smile on the eye/nose panel cannot control both corners.
    assert abs(landmarks["mouth_left_corner"]["uv"][0] -
               landmarks["mouth_right_corner"]["uv"][0]) > 0.15
