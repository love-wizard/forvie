"""Keep the blink diagnostic reproducible without calling it accepted art."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_blink_overlay_probe_keeps_two_editable_lids(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "blink-overlay.blend"
    preview = tmp_path / "blink-overlay"
    result = subprocess.run(
        [blender, "-b", "--python",
         str(ROOT / "art/forest01/candidates/probe_mobile_blink_overlay.py"), "--",
         str(ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v5-earfix-face.blend"),
         str(target), str(preview)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert [eye["eye"] for eye in report["eyes"]] == ["outer", "frontal"]
    assert all(eye["ray_misses"] == 0 and eye["vertices"] == 120
               for eye in report["eyes"])
    assert all(preview.with_name(preview.name + f"-{pose}.png").exists()
               for pose in ("open", "half", "closed"))
    assert report["status"] == "visual_probe_only"
