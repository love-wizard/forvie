"""The tail repair must improve the bent shell without changing its neutral face."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/locomotion-v1"


def test_tapered_tail_repair_preserves_neutral_and_reduces_local_stretch(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "tail-repaired.blend"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(CASE / "repair_tail_foreign_weights_probe.py"), "--",
         str(CASE / "run-fold-v21.blend"), str(output),
         "--strength=0.3", "--rings=3", "--preserve-frame1"],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert len(report["seed_vertices"]) == 21
    assert len(report["changed_vertices"]) == 50
    assert report["neutral_max_all_error_after_m"] < 0.00001
    before, after = report["deformation_before"], report["deformation_after"]
    assert before["tail_edges"] == after["tail_edges"] == 409
    assert after["tail_over_2"] <= before["tail_over_2"] - 3
    assert after["tail_max"] < before["tail_max"]
    assert after["global_over_2"] < before["global_over_2"]
    assert after["global_max"] <= before["global_max"]


def test_tail_closeup_review_uses_fixed_side_and_threequarter_cameras(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(CASE / "render_run_joint_pose_probe.py"), "--",
         str(CASE / "run-tail-weight-v22.blend"), str(tmp_path),
         "--tail-closeup"],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert {item.name for item in tmp_path.glob("*.png")} == {
        f"{view}-{frame:03d}.png"
        for view in ("side", "threequarter") for frame in (1, 9, 21)
    }
    assert all(item.stat().st_size > 100_000 for item in tmp_path.glob("*.png"))
