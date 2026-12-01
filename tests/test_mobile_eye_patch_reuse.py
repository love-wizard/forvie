"""Verify the painted eye survives the editable socket diagnostic."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "art/forest01/candidates"


def test_approved_iris_patch_is_reused_behind_blink_lids(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "eye-patch.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "probe_mobile_eye_patch_reuse.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-joined-eyes-v3-slanted.blend"),
         str(CANDIDATES / "trellis2-forest-spirit-mobile-face-atlas-v3.blend"),
         str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert set(report["eyes"]) == {"outer", "frontal"}
    assert all(15 <= eye["faces"] <= 25 and eye["vertices"] >= 16
               for eye in report["eyes"].values())
    assert all(eye["blink_shape_key"] and eye["subdivision_levels"] == 2
               for eye in report["eyes"].values())
    assert report["status"] == "visual_probe_only"
    assert not (ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritBlink.usdz").exists()


def test_narrow_socket_preserves_two_manifold_eye_openings(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "narrow-socket.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_joined_face_eyes_slanted.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-joined-socket-v1.blend"),
         str(target), "--narrow-socket"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["panel_boundary_edges"] == 0
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert {name: eye["boundary_edges"] for name, eye in report["eyes"].items()} == {
        "outer": 21, "frontal": 25,
    }
