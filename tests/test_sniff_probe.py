"""The rejected sniff study must remain editable and reproducible."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/interaction-sniff-v1"
SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
PROFILE = ROOT / "art/forest01/motion-profile-v1.json"


def blender(script, *args):
    result = subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b",
        "--python", str(script), "--", *map(str, args),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_sniff_neck_drop_rebuilds_without_moving_planted_paws(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    first = tmp_path / "sniff-v1.blend"
    second = tmp_path / "sniff-v2.blend"
    blender(ROOT / "script/compile-pet-motions.py", SOURCE, PROFILE,
            CASE / "sniff-recipe-v1.json", first)
    blender(CASE / "build_sniff_neck_drop.py", first, second)
    compiled = json.loads(first.with_suffix(".json").read_text())
    report = json.loads(second.with_suffix(".json").read_text())
    assert compiled["clips"]["Sniff"]["frames"] == [1, 82]
    assert compiled["clips"]["Sniff"]["max_paw_drift_m"] < .002
    assert report["neck_drop_m_by_frame"]["55"] == .075
    assert report["max_paw_drift_m"] < .002
    assert report["minimum_world_z_m"] > -.51
    assert report["samples"]["82"]["paw_drift_m"] == 0
    assert report["status"] == "visual_review_required"
