"""The rejected hind-sole weight-transfer probe stays measurable and repeatable."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend"
REPAIR = ROOT / "script/repair-pet-hind-sole-weights.py"
GRADIENT = ROOT / "script/repair-pet-hind-sole-gradient.py"
SEAM_AUDIT = ROOT / "script/audit-pet-hind-sole-seam.py"
RENDER = ROOT / "script/render-pet-hind-sole-bend.py"
GEODESIC = ROOT / "art/forest01/candidates/locomotion-v1/repair_hind_geodesic_probe.py"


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


def test_gradient_removes_hard_transfer_boundary_without_approving_foot(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    hard = tmp_path / "hard.blend"
    gradient = tmp_path / "gradient.blend"
    run_repair(blender, SOURCE, hard)
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python", str(GRADIENT),
         "--", str(SOURCE), str(gradient)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    gradient_report = json.loads(gradient.with_suffix(".json").read_text())
    assert gradient_report["vertices_changed"] > 141
    assert gradient_report["neutral_max_position_error_m"] < 1e-6
    assert gradient_report["status"] == "gradient_candidate_deformation_review_required"

    def seam_report(candidate, name):
        report = tmp_path / f"{name}.json"
        result = subprocess.run(
            [blender, "--python-exit-code", "1", "-b", "--python",
             str(SEAM_AUDIT), "--", str(SOURCE), str(candidate), str(report)],
            capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return json.loads(report.read_text())

    hard_seam = seam_report(hard, "hard-seam")
    gradient_seam = seam_report(gradient, "gradient-seam")
    assert hard_seam["max_fixed_to_source_ratio"] > 5
    assert gradient_seam["max_fixed_to_source_ratio"] < 1.1
    image = tmp_path / "gradient-bent.png"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python", str(RENDER),
         "--", str(gradient), str(image)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert image.stat().st_size > 100_000


def test_geodesic_probe_is_repeatable_evidence_not_a_visual_approval(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    candidate = tmp_path / "geodesic.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python", str(GEODESIC),
         "--", str(SOURCE), str(candidate)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert report["status"] == "geodesic_candidate_visual_rejected"
    assert report["vertices_changed"] == 459
    assert report["neutral_max_position_error_m"] < 1e-6
    seam = tmp_path / "seam.json"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python", str(SEAM_AUDIT),
         "--", str(SOURCE), str(candidate), str(seam)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert 1 < json.loads(seam.read_text())["max_fixed_to_source_ratio"] < 1.2
