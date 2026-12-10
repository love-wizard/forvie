"""Protect the mouth surface diagnosis used before facial retopology."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend"
REGION = ROOT / "art/forest01/candidates/expression-mouth-v1/mouth-visible-grid-v1.json"
SIDE_SOURCE = ROOT / "art/forest01/candidates/expression-mouth-v1/mouth-panel-neutral-v2-extract.blend"
SIDE_REGION = ROOT / "art/forest01/candidates/expression-mouth-v1/mouth-side-visible-grid-v1.json"


def test_visible_mouth_map_detects_mesh_and_uv_seams(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    report_path = tmp_path / "mouth-surface.json"
    run = subprocess.run([
        blender, "--python-exit-code", "1", "-b", "--python",
        str(ROOT / "script/audit-pet-visible-surface.py"), "--",
        str(SOURCE), str(REGION), str(report_path),
    ], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    report = json.loads(report_path.read_text())
    assert report["grid"] == {"y_count": 29, "z_count": 13, "hit_count": 291}
    hits = [sample for row in report["samples"] for sample in row if sample]
    assert {sample["mesh"] for sample in hits} == {
        "WB_FS_v1.0_continuous_mobile_probe", "WB_FS_continuous_face_panel"}
    # These discontinuities make a contiguous eye-panel brush or naive mouth cut unsafe.
    assert any(edge["mesh_change"] for edge in report["discontinuities"])
    assert any((edge["uv_gap"] or 0) > 0.5
               for edge in report["discontinuities"])
    assert any(edge["depth_gap_m"] > 0.06
               for edge in report["discontinuities"])


def test_side_mouth_map_identifies_face_layer_above_mouth_panel(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    report_path = tmp_path / "side-mouth-surface.json"
    run = subprocess.run([
        blender, "--python-exit-code", "1", "-b", "--python",
        str(ROOT / "script/audit-pet-visible-surface.py"), "--",
        str(SIDE_SOURCE), str(SIDE_REGION), str(report_path),
    ], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    report = json.loads(report_path.read_text())
    assert report["grid"] == {"x_count": 29, "z_count": 17, "hit_count": 327}
    # Same x coordinate: the first visible shell changes between the lower
    # mouth panel and the upper face, so a mouth-panel-only side mark vanishes.
    x_index = round((0.35 - 0.28) / 0.005)
    lower = report["samples"][round((0.09 - 0.06) / 0.005)][x_index]
    upper = report["samples"][round((0.11 - 0.06) / 0.005)][x_index]
    assert lower["mesh"] == "WB_FS_mouth_surface_panel_candidate"
    assert upper["mesh"] == "WB_FS_continuous_face_panel"
