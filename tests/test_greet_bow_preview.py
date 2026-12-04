"""GreetBow remains a grounded, isolated Debug candidate until visual approval."""

import json
from pathlib import Path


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
    repaired_main = CASE / "greet-bow-v21-main.usdz"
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
    ear_surface = json.loads((CASE / "greet-bow-v21-ear.json").read_text())
    ear_binding = json.loads((CASE / "greet-bow-v21-bind.json").read_text())
    assert ear_surface["removed_body_faces"] == 29
    assert ear_surface["replacement_triangles"] == 15
    assert ear_surface["body_triangles"] + ear_surface["face_triangles"] == 14803
    assert ear_surface["boundary_edges_after"] == ear_surface["boundary_edges_before"]
    assert ear_surface["status"] == "debug_visual_review_required"
    assert ear_binding["binding_compatible"]
    assert ear_binding["changed_bind_joints"] == []
    project = (ROOT / "apps/ios/project.yml").read_text()
    release = project.split("Release:", 1)[1].split("dependencies:", 1)[0]
    assert "ForestSpiritGreetBowPreview.usdz" in release
    assert "ForestSpiritGreetBowMainPreview.usdz" in release
