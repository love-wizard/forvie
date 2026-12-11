"""Keep the rejected hind strip study reproducible without changing its source."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/locomotion-v1/hind-surface-rebuild-brief-v1"
SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_hind_strip_study_preserves_source_and_existing_mesh_boundary(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    before = digest(SOURCE)
    output = tmp_path / "strip.blend"
    result = subprocess.run([
        blender, "-b", "--python-exit-code", "1", "--python",
        str(CASE / "strip-retopo-review-v1/build_hind_strip_probe.py"), "--",
        str(SOURCE), str(CASE / "visible-outer-leg-r6.json"), str(output),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert digest(SOURCE) == before
    report = json.loads(output.with_suffix(".json").read_text())
    assert output.is_file()
    assert report["cut_faces"] == 135
    assert report["cut_boundary_edges"] == 39
    assert report["boundary_edges"] == report["nonmanifold_edges"] == 60
    assert report["target_triangles"] <= 15_000
    assert report["status"] == "offline_visual_probe"


def test_hind_cross_section_probe_is_reproducible_but_not_promoted(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    before = digest(SOURCE)
    output = tmp_path / "cross-section.blend"
    result = subprocess.run([
        blender, "-b", "--python-exit-code", "1", "--python",
        str(CASE / "cross-section-review-v1/build_hind_cross_section_probe.py"), "--",
        str(SOURCE), str(CASE / "visible-outer-leg-r6.json"), str(output),
    ], capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert digest(SOURCE) == before
    report = json.loads(output.with_suffix(".json").read_text())
    assert output.is_file()
    assert report["cut_faces"] == 269
    assert report["cut_boundary"] == 67
    assert report["cross_sections"] == 11
    assert report["old_boundary"] == report["new_boundary"] == 60
    assert report["new_nonmanifold"] == 60
    assert report["new_triangles"] <= 15_000
    assert report["status"] == "offline_visual_probe"
