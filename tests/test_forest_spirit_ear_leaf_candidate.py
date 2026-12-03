"""Guard the editable, static ear-leaf probe against accidental promotion."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v9-earfix-visible.blend"
BUILDER = ROOT / "art/forest01/candidates/ear-inner-topology-review-v2/build_parametric_leaf.py"
REVIEWER = ROOT / "art/forest01/candidates/ear-inner-topology-review-v2/render_ear_touch_review.py"
EAR_ACTION = ROOT / "art/forest01/candidates/interaction-ear-v1/ear-touch-listen-v4.blend"


def test_ear_leaf_probe_is_editable_and_stays_isolated(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender is unavailable")

    before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    output = tmp_path / "ear-leaf.blend"
    result = subprocess.run(
        [blender, "-b", str(SOURCE), "--python", str(BUILDER), "--",
         str(SOURCE), str(output), str(tmp_path / "review"), "--no-render"],
        cwd=ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert output.stat().st_size > 0
    assert report["source_triangles"] == 14_958
    assert report["leaf_triangles"] == 96
    assert report["candidate_triangles"] == 15_054
    assert report["skinned_leaf_vertices"] == 81
    assert report["leaf_bones"] == ["ear_l_base", "ear_l_tip", "head"]
    assert report["leaf_objects"] == ["EarLeafLower", "EarLeafMiddle", "EarLeafUpper"]
    assert report["status"] == "skinned_visual_candidate_only"
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == before
    assert not list(tmp_path.glob("review-*.png"))


def test_ear_leaf_follows_real_ear_touch_and_returns_to_rest(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender is unavailable")

    candidate = ROOT / "art/forest01/candidates/ear-inner-topology-review-v2/parametric-leaf-v1.blend"
    prefix = tmp_path / "ear-touch"
    result = subprocess.run(
        [blender, "-b", str(candidate), "--python", str(REVIEWER), "--",
         str(candidate), str(EAR_ACTION), str(prefix), "--no-render"],
        cwd=ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(prefix.with_suffix(".json").read_text())
    assert report["status"] == "offline_pose_preview_only"
    assert report["action"] == "WB_FS_v1.0_EarTouch"
    assert report["leaf_vertex_count"] == 81
    assert report["frames"]["22"]["max_displacement_m"] > 0.05
    assert report["frames"]["43"]["max_displacement_m"] < 0.001
    assert not list(tmp_path.glob("ear-touch-*.png"))
