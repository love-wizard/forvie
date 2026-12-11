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


def test_complete_hind_core_has_one_hip_loop_and_tube_preserves_mesh_boundary(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    before = digest(SOURCE)
    core = CASE / "circumferential-cut-v1"
    selection = tmp_path / "selection.blend"
    tube = tmp_path / "tube.blend"
    for script, args in (
        ("select_hind_leg_core.py", [SOURCE, CASE / "visible-outer-leg-r6.json", selection]),
        ("build_hind_leg_tube_probe.py", [SOURCE, selection.with_suffix(".json"), tube]),
    ):
        result = subprocess.run([
            blender, "-b", "--python-exit-code", "1", "--python", str(core / script),
            "--", *(str(arg) for arg in args),
        ], capture_output=True, text=True, timeout=120)
        assert result.returncode == 0, result.stdout + result.stderr
    assert digest(SOURCE) == before
    selected = json.loads(selection.with_suffix(".json").read_text())
    built = json.loads(tube.with_suffix(".json").read_text())
    assert selected["source_sha256"] == before
    assert selected["face_count"] == 296
    assert selected["boundary_edges"] == len(selected["boundary_vertices"]) == 24
    assert selected["lower_seed_overlap"] == 212
    assert built["selected_faces"] == 296
    assert built["hip_boundary_edges"] == 24
    assert built["original_boundary_edges"] == built["candidate_boundary_edges"] == 60
    assert built["candidate_nonmanifold_edges"] == 60
    assert built["candidate_triangles"] <= 15_000
    assert built["status"] == "offline_visual_probe"

    stale = dict(selected, source_sha256="0" * 64)
    stale_path = tmp_path / "stale-selection.json"
    stale_path.write_text(json.dumps(stale))
    rejected = subprocess.run([
        blender, "-b", "--python-exit-code", "1", "--python",
        str(core / "build_hind_leg_tube_probe.py"), "--",
        str(SOURCE), str(stale_path), str(tmp_path / "must-not-build.blend"),
    ], capture_output=True, text=True, timeout=120)
    assert rejected.returncode != 0
    assert not (tmp_path / "must-not-build.blend").exists()


def test_signed_hind_bend_probe_changes_flight_but_closes_seam(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = ROOT / "art/forest01/candidates/locomotion-v1/jump-inplace-v11.blend"
    before = digest(source)
    output = tmp_path / "signed-bend.blend"
    result = subprocess.run([
        blender, "-b", "--python-exit-code", "1", "--python",
        str(ROOT / "art/forest01/candidates/locomotion-v1/probe_jump_signed_hind_bend.py"),
        "--", str(source), str(output), str(tmp_path / "review"), "--skip-render",
    ], capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert digest(source) == before
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["source_sha256"] == before
    assert min(report["apex_hind_toe_delta_m"].values()) > 0.2
    assert report["seam_max_delta_m"] < 1e-5
    assert report["status"] == "offline_visual_probe"
