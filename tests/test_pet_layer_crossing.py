"""A layer can cross in front even when edge-stretch checks stay clean."""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess

import pytest


PATH = Path(__file__).resolve().parents[1] / "script/audit-pet-layer-crossing.py"
SPEC = importlib.util.spec_from_file_location("pet_layer_crossing", PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_newly_exposed_backface_identifies_candidate_face():
    source = {(1, 2): (6846, 0.348), (3, 4): (42, 0.8), (5, 6): None}
    candidate = {(1, 2): (14399, -0.833), (3, 4): (43, 0.5), (5, 6): (99, -0.9)}
    assert MODULE.newly_exposed(source, candidate) == [{
        "pixel": [1, 2], "source_face": 6846, "candidate_face": 14399,
        "source_facing": 0.348, "candidate_facing": -0.833,
    }]


def test_matching_backface_does_not_count_as_new_exposure():
    assert MODULE.newly_exposed({(0, 0): (1, -0.5)}, {(0, 0): (2, -0.7)}) == []


def test_geodesic_weight_probe_exposes_hidden_toe_layer(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    root = PATH.parents[1]
    source = root / "art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend"
    candidate = tmp_path / "geodesic.blend"
    repair = root / "art/forest01/candidates/locomotion-v1/repair_hind_geodesic_probe.py"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python", str(repair),
         "--", str(source), str(candidate)], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    report = tmp_path / "crossing.json"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python", str(PATH), "--",
         str(source), str(candidate), str(report),
         "--mesh", "WB_FS_v1.0_continuous_mobile_probe",
         "--bone", "front_l_upper", "--bone", "front_r_upper", "--bend", "35",
         "--center=-.06,0,-.37", "--offset", "0,-2,.28", "--scale", ".42",
         "--rect", "190,380,325,520", "--resolution", "600"],
        capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    data = json.loads(report.read_text())
    assert data["sample_count"] == 1224
    assert data["new_backface_pixels"] == 100
    assert data["candidate_faces"]["14399"] == 6

    recess_script = root / "art/forest01/candidates/locomotion-v1/recess_hind_inner_probe.py"
    recessed = tmp_path / "recessed.blend"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python", str(recess_script),
         "--", str(candidate), str(recessed), "--shin-mm", "12"],
        capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    probe = json.loads(recessed.with_suffix(".json").read_text())
    assert probe["toe"]["changed_vertices"] == 93
    assert probe["shin"]["changed_vertices"] == 63
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python", str(PATH), "--",
         str(source), str(recessed), str(report),
         "--mesh", "WB_FS_v1.0_continuous_mobile_probe",
         "--bone", "front_l_upper", "--bone", "front_r_upper", "--bend", "35",
         "--center=-.06,0,-.37", "--offset", "0,-2,.28", "--scale", ".42",
         "--rect", "190,380,325,520", "--resolution", "600"],
        capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(report.read_text())["new_backface_pixels"] == 5

    rebuild_script = root / "art/forest01/candidates/locomotion-v1/rebuild_hind_uv_island_probe.py"
    rebuilt = tmp_path / "rebuilt.blend"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python", str(rebuild_script),
         "--", str(recessed), str(rebuilt)], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    rebuilt_report = json.loads(rebuilt.with_suffix(".json").read_text())
    assert rebuilt_report["removed_faces"] == 14
    assert rebuilt_report["new_faces"] == 8
    assert rebuilt_report["body_triangles"] == 14716
    assert rebuilt_report["shape_keys"] == 2
    assert rebuilt_report["nonmanifold_edges_before"] == rebuilt_report["nonmanifold_edges_after"] == 60
    assert rebuilt_report["status"] == "visual_rejected_fold_replacement"
