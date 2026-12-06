"""GreetBow remains a grounded, isolated Debug candidate until visual approval."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/interaction-greet-bow-v1"


def test_greet_bow_source_and_binding_are_consistent():
    recipe = json.loads((CASE / "greet-bow-recipe-v1.json").read_text())["clips"][0]
    report = json.loads((CASE / "greet-bow-v1.json").read_text())["clips"]["GreetBow"]
    binding = json.loads((CASE / "greet-bow-v1-bind.json").read_text())
    assert recipe["name"] == "GreetBow"
    assert recipe["keys"][0][1:] == recipe["keys"][-1][1:]
    assert report["frames"] == [1, 76]
    assert report["max_paw_drift_m"] < .002
    assert report["loop_error_degrees"] < .05
    assert all(sample["vertices_below_ground_allowance"] == 0
               for sample in report["samples"].values())
    assert binding["binding_compatible"]
    assert binding["changed_bind_joints"] == []


def test_greet_bow_preview_is_exact_candidate_and_excluded_from_release():
    candidate = CASE / "greet-bow-v1.usdz"
    preview = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritGreetBowPreview.usdz"
    assert candidate.read_bytes() == preview.read_bytes()
    repaired_main = ROOT / "art/forest01/candidates/ear-inner-topology-review-v5/ear-inner-v5.usdz"
    main_preview = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritGreetBowMainPreview.usdz"
    assert repaired_main.read_bytes() == main_preview.read_bytes()
    repaired_binding = json.loads((CASE / "greet-bow-v8-bind.json").read_text())
    repaired_source = json.loads((CASE / "greet-bow-v8-split-face.json").read_text())
    assert repaired_binding["binding_compatible"]
    assert repaired_binding["changed_bind_joints"] == []
    assert repaired_source["body_triangles"] + repaired_source["face_triangles"] == 14958
    assert repaired_source["face_triangles"] == 236
    assert len(repaired_source["recolored_source_faces"]) == 7
    assert len(repaired_source["moved_body_vertices"]) == 3
    assert repaired_source["status"] == "debug_visual_review_required"
    surface = json.loads((CASE / "greet-bow-v17-chest.json").read_text())
    surface_binding = json.loads((CASE / "greet-bow-v17-bind.json").read_text())
    assert surface["removed_body_faces"] == 159
    assert surface["replacement_triangles"] == 18
    assert surface["body_triangles"] + surface["face_triangles"] == 14817
    assert surface["shape_keys"] == ["Basis", "Breathe"]
    assert surface["status"] == "debug_visual_review_required"
    assert surface_binding["binding_compatible"]
    assert surface_binding["changed_bind_joints"] == []
    ear_surface = json.loads((CASE / "greet-bow-v22-ear.json").read_text())
    ear_binding = json.loads((CASE / "greet-bow-v22-bind.json").read_text())
    surface_parity = json.loads((CASE / "greet-bow-v22-parity.json").read_text())
    animation_parity = json.loads((CASE / "greet-bow-v22-animation-parity.json").read_text())
    assert ear_surface["removed_body_faces"] == 29
    assert ear_surface["replacement_triangles"] == 15
    assert ear_surface["body_triangles"] + ear_surface["face_triangles"] == 14803
    assert ear_surface["boundary_edges_after"] == ear_surface["boundary_edges_before"]
    assert ear_surface["removed_orphan_edges"] == 31
    assert ear_surface["nonmanifold_edges_after"] == ear_surface["nonmanifold_edges_before"]
    assert ear_surface["status"] == "debug_visual_review_required"
    assert ear_binding["binding_compatible"]
    assert ear_binding["changed_bind_joints"] == []
    assert surface_parity["surface_equal"]
    assert surface_parity["source_summary"]["edges"] - surface_parity["target_summary"]["edges"] == 31
    assert animation_parity["animation_identical"]
    assert animation_parity["max_numeric_delta"] == 0
    project = (ROOT / "apps/ios/project.yml").read_text()
    release = project.split("Release:", 1)[1].split("dependencies:", 1)[0]
    assert "ForestSpiritGreetBowPreview.usdz" in release
    assert "ForestSpiritGreetBowMainPreview.usdz" in release


def test_greet_bow_orphan_edge_repair_keeps_visible_mesh_data():
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender is required for surface parity audit")
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/audit-pet-surface-parity.py"), "--",
         str(CASE / "greet-bow-v21-ear.blend"),
         str(CASE / "greet-bow-v22-ear.blend"),
         "WB_FS_v1.0_continuous_mobile_probe"],
        check=True, capture_output=True, text=True,
    )
    line = next(line for line in result.stdout.splitlines()
                if line.startswith("PET_SURFACE_PARITY "))
    report = json.loads(line.removeprefix("PET_SURFACE_PARITY "))
    assert report["surface_equal"]
    assert report["source_summary"]["edges"] - report["target_summary"]["edges"] == 31
