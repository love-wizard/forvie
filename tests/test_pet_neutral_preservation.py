"""Weight edits can be reverted at neutral without erasing facial Shape Keys."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/locomotion-v1"


def run_blender(blender, script, *args):
    return subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python", str(script),
         "--", *map(str, args)],
        capture_output=True, text=True, timeout=60, cwd=ROOT,
    )


def test_shoulder_weight_edit_can_restore_reference_pose_and_shape_deltas(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    reference = Path("art/forest01/candidates/locomotion-v1/run-tail-weight-v22.blend")
    edited = tmp_path / "edited.blend"
    result = run_blender(blender, CASE / "repair_shoulder_weight_field_probe.py",
                         reference, Path("art/forest01/candidates/locomotion-v1/run-tail-weight-v22-deformation.json"),
                         edited, "--strength=1.0")
    assert result.returncode == 0, result.stdout + result.stderr
    restored = tmp_path / "restored.blend"
    result = run_blender(blender, ROOT / "script/preserve-pet-neutral-after-weights.py",
                         reference, edited, restored, 1)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(restored.with_suffix(".json").read_text())
    assert report["changed_vertices"] >= 580
    assert report["neutral_max_error_before_m"] > 0.01
    assert report["neutral_max_error_after_m"] < 0.00001
    assert report["relative_shape_max_error_m"] == 0

    deformation = tmp_path / "deformation.json"
    result = run_blender(blender, ROOT / "script/audit-pet-deformation.py",
                         restored, deformation, 1, 9)
    assert result.returncode == 0, result.stdout + result.stderr
    before = json.loads((CASE / "run-tail-weight-v22-deformation.json").read_text())
    after = json.loads(deformation.read_text())
    # The neutral gate is independent of the bent-pose gate: this candidate
    # reduces edge count but raises the maximum stretch and stays offline.
    assert after["stretch_over_2"] < before["stretch_over_2"]
    assert after["max_stretch_ratio"] > before["max_stretch_ratio"]


def test_hind_knee_probe_improves_full_run_without_changing_neutral(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    reference = Path("art/forest01/candidates/locomotion-v1/run-tail-weight-v22.blend")
    audit = Path("art/forest01/candidates/locomotion-v1/run-tail-weight-v22-frame18-deformation.json")
    edited = tmp_path / "knee-raw.blend"
    result = run_blender(blender, CASE / "repair_hind_knee_weight_probe.py",
                         reference, audit, edited, "--strength=0.2")
    assert result.returncode == 0, result.stdout + result.stderr

    restored = tmp_path / "knee-restored.blend"
    result = run_blender(blender, ROOT / "script/preserve-pet-neutral-after-weights.py",
                         reference, edited, restored, 1)
    assert result.returncode == 0, result.stdout + result.stderr
    neutral = json.loads(restored.with_suffix(".json").read_text())
    assert neutral["changed_vertices"] >= 140
    assert neutral["neutral_max_error_after_m"] < 0.000005
    assert neutral["relative_shape_max_error_m"] == 0

    series_path = tmp_path / "series.json"
    result = run_blender(blender, ROOT / "script/audit-pet-deformation-series.py",
                         restored, series_path)
    assert result.returncode == 0, result.stdout + result.stderr
    before = json.loads((CASE / "run-tail-weight-v22-series.json").read_text())
    after = json.loads(series_path.read_text())
    assert after["first_frame"] == before["first_frame"] == 1
    assert after["last_frame"] == before["last_frame"] == 25
    assert after["worst_frame"] == 18
    assert after["max_stretch_ratio"] < before["max_stretch_ratio"] - 0.4
    assert after["max_stretch_over_2"] < before["max_stretch_over_2"] - 8
    assert after["frames"]["9"] == before["frames"]["9"]

    review = tmp_path / "review"
    result = run_blender(blender, CASE / "render_run_joint_pose_probe.py",
                         restored, review, "--frames=1,18")
    assert result.returncode == 0, result.stdout + result.stderr
    assert sorted(path.name for path in review.glob("*.png")) == [
        "side-001.png", "side-018.png", "threequarter-001.png",
        "threequarter-018.png",
    ]
