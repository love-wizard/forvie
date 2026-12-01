"""Check that a mouth opening is visible without changing the resting face."""

import json
import shutil
import subprocess
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
PRODUCTION_SOURCE = ROOT / "art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend"
CASE = ROOT / "art/forest01/candidates/expression-mouth-v1"


def blender(script, *args):
    result = subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
        str(CASE / script), "--", *map(str, args),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def test_budget_audits_do_not_assume_easy_backside_decimation():
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    counts = []
    for script, marker in (("audit_budget_vertices.py", "BUDGET_CANDIDATE_COUNT"),
                           ("audit_budget_edges.py", "BUDGET_EDGE_COUNT")):
        result = subprocess.run([
            shutil.which("blender"), "--python-exit-code", "1", "-b",
            str(PRODUCTION_SOURCE), "--python", str(CASE / script),
        ], capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        line = next(line for line in result.stdout.splitlines() if line.startswith(marker))
        counts.append(int(line.split()[-1]))
    # The current mother has no broad pool of planar, UV-continuous vertices;
    # short edges alone are not a safe triangle-budget source.
    assert counts[0] <= 1
    assert counts[1] > 100


def test_mouth_split_resting_identity_and_visible_opening(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    candidate = tmp_path / "mouth.blend"
    blender("build_mouth_split.py", SOURCE, candidate)
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert report["original_triangles"] == 14958
    assert report["triangles"] <= 15000
    assert report["split_edges"] == report["matched_edges"] >= 3
    assert report["boundary_edges"] == 0
    assert report["bones"] == 31
    assert report["shape_keys"] == ["Basis", "Breathe", "MouthOpen"]
    assert report["default_mouth_open_weight"] == 0
    assert report["max_lower_shift_m"] > 0.015
    assert report["status"] == "visual_candidate_only"

    baseline_dir, candidate_dir = tmp_path / "baseline", tmp_path / "candidate"
    blender("render_mouth_open.py", SOURCE, baseline_dir, "--neutral-only")
    blender("render_mouth_open.py", candidate, candidate_dir)
    for view in ("front", "side"):
        before = rgb(baseline_dir / f"mouth-{view}-neutral.png")
        after = rgb(candidate_dir / f"mouth-{view}-neutral.png")
        assert np.abs(before - after).mean() < 0.5

    closed = rgb(candidate_dir / "mouth-front-neutral.png")
    opened = rgb(candidate_dir / "mouth-front-open.png")
    pixel_change = np.abs(closed - opened).max(axis=2)
    # The mouth must read as an actual opening while the forehead stays still.
    assert pixel_change[510:610, 260:490].mean() > 15
    assert pixel_change[:400].mean() < 1


def test_mouth_split_usdz_opens_at_zero_weight(tmp_path):
    if not all(shutil.which(tool) for tool in ("blender", "usdzip", "usdchecker", "usdcat")):
        pytest.skip("USD command-line tools are unavailable")
    candidate = tmp_path / "mouth.blend"
    blender("build_mouth_split.py", SOURCE, candidate)
    target = tmp_path / "review" / "mouth.usdz"
    exporter = ROOT / "script/export-pet-skin-review-main.py"
    result = subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
        str(exporter), "--", str(candidate), str(SOURCE), str(target),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    checked = subprocess.run(["usdchecker", "--arkit", str(target)],
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    usd = subprocess.run(["usdcat", str(target)], capture_output=True, text=True)
    assert usd.returncode == 0, usd.stderr
    assert 'blendShapes = ["Breathe", "MouthOpen"]' in usd.stdout
    assert "1: [0, 0]" in usd.stdout

    motion = tmp_path / "review" / "mouth-motion.usdz"
    blender("export_mouth_motion_review.py", candidate, motion)
    motion_usd = subprocess.run(["usdcat", str(motion)], capture_output=True, text=True)
    assert motion_usd.returncode == 0, motion_usd.stderr
    for keyframe in ("1: [0, 0]", "13: [0, 0.5]", "19: [0, 1]", "37: [0, 0]"):
        assert keyframe in motion_usd.stdout


def test_split_face_mother_keeps_neutral_and_exports_animated_mouth(tmp_path):
    if not all(shutil.which(tool) for tool in ("blender", "usdzip", "usdchecker", "usdcat")):
        pytest.skip("Blender/USD command-line tools are unavailable")
    candidate = tmp_path / "split-mouth.blend"
    blender("build_mouth_split.py", PRODUCTION_SOURCE, candidate)
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert report["original_triangles"] == 14958
    assert report["triangles"] <= 15000
    assert report["other_triangles"] == 236
    assert abs(report["boundary_length_m"] - report["source_boundary_length_m"]) < 1e-5
    assert report["default_mouth_open_weight"] == 0

    baseline_dir, candidate_dir = tmp_path / "baseline", tmp_path / "candidate"
    blender("render_mouth_open.py", PRODUCTION_SOURCE, baseline_dir, "--neutral-only")
    blender("render_mouth_open.py", candidate, candidate_dir)
    for view in ("front", "side"):
        before = rgb(baseline_dir / f"mouth-{view}-neutral.png")
        after = rgb(candidate_dir / f"mouth-{view}-neutral.png")
        assert np.abs(before - after).mean() < 0.5
    closed = rgb(candidate_dir / "mouth-front-neutral.png")
    opened = rgb(candidate_dir / "mouth-front-open.png")
    assert np.abs(closed - opened).max(axis=2)[510:610, 260:490].mean() > 15

    target = tmp_path / "export" / "mouth.usdz"
    exporter = ROOT / "art/forest01/candidates/expression-eye-v1/export_split_face_usdz.py"
    result = subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
        str(exporter), "--", str(candidate), str(target),
        "--expected-triangles=14995", "--mouth-motion",
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    checked = subprocess.run(["usdchecker", "--arkit", str(target)],
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    usd = subprocess.run(["usdcat", str(target)], capture_output=True, text=True)
    assert usd.returncode == 0, usd.stderr
    assert 'blendShapes = ["Breathe", "Breathe2", "MouthOpen"]' in usd.stdout
    for keyframe in ("1: [0, 0, 0]", "13: [0, 0, 0.5]", "19: [0, 0, 1]", "37: [0, 0, 0]"):
        assert keyframe in usd.stdout
    shipped = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
    with zipfile.ZipFile(shipped) as original, zipfile.ZipFile(target) as proposed:
        for texture in ("WB-mobile-nearest-color.png", "WB-forest-spirit-face-atlas.png"):
            name = f"textures/{texture}"
            assert original.read(name) == proposed.read(name)

    static_target = tmp_path / "export" / "mouth-static.usdz"
    static_result = subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
        str(exporter), "--", str(candidate), str(static_target),
        "--expected-triangles=14995", "--mouth-open-static",
    ], capture_output=True, text=True)
    assert static_result.returncode == 0, static_result.stdout + static_result.stderr
    static_usd = subprocess.run(["usdcat", str(static_target)], capture_output=True, text=True)
    assert static_usd.returncode == 0, static_usd.stderr
    assert "1: [0, 0, 1]" in static_usd.stdout
