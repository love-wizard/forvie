"""Keep the rejected Startle study reproducible without marking it ready."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
RECIPE = ROOT / "art/forest01/candidates/expression-startle-v1/startle-only-v1.json"


def test_startle_probe_has_grounded_recovery_but_no_visual_approval(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    recipe = json.loads(RECIPE.read_text())
    assert [clip["name"] for clip in recipe["clips"]] == ["Startle"]
    output = tmp_path / "startle.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/compile-pet-motions.py"), "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"),
         str(ROOT / "art/forest01/motion-profile-v1.json"), str(RECIPE), str(output)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())["clips"]["Startle"]
    assert report["frames"] == [1, 37]
    assert report["max_paw_drift_m"] < 0.001
    assert report["loop_error_degrees"] < 0.05
    assert report["max_rotation_degrees"]["head"] > 15
