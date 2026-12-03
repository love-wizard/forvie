"""The rejected hind-sole weight-transfer probe stays measurable and repeatable."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend"
REPAIR = ROOT / "script/repair-pet-hind-sole-weights.py"


def run_repair(blender, source, target):
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python", str(REPAIR),
         "--", str(source), str(target)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(target.with_suffix(".json").read_text())


def test_hind_sole_probe_preserves_neutral_and_unmodified_skin(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    repaired = tmp_path / "hind-sole-fixed.blend"
    report = run_repair(blender, SOURCE, repaired)
    assert report["bones"] == 31
    assert report["total_triangles"] == 14_958
    assert report["vertices_changed"] == 141
    assert report["front_weight_transferred"] > 18
    assert report["remaining_front_weight_on_changed_vertices"] == 0
    assert report["neutral_max_position_error_m"] < 1e-6
    assert report["unmodified_vertex_max_bent_error_m"] < 1e-6
    assert report["max_bent_sole_correction_m"] > 0.05
    assert report["status"] == "candidate_deformation_review_required"
    assert repaired.stat().st_size > 100_000

    repeated = run_repair(blender, repaired, tmp_path / "repeat.blend")
    assert repeated["vertices_changed"] == 0
    assert repeated["front_weight_transferred"] == 0
