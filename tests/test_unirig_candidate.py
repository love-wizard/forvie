"""Rebuild the UniRig review while keeping the approved pet's appearance."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "art/forest01/candidates"
RIGGED = CANDIDATES / "trellis2-forest-spirit-unirig-autorig-v1.glb"
APPROVED = CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"


def run_blender(script, *args):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / script), "--", *map(str, args)],
        capture_output=True, text=True, timeout=120,
    )
    # Blender can return 0 after a Python traceback, so check the artifact too.
    assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr, (
        result.stdout, result.stderr
    )


def test_unirig_needs_axis_and_helper_cleanup_but_preserves_mesh(tmp_path):
    corrected = tmp_path / "corrected.blend"
    run_blender("prepare_unirig_review.py", RIGGED, APPROVED, corrected)
    report = json.loads(corrected.with_suffix(".json").read_text())
    assert report["removed_helpers"] == ["Icosphere"]
    assert report["triangles"] == 14_958
    assert report["weighted_vertices"] == report["vertices"] == 44_872
    assert report["geometry_distance_p95_m"] < 1e-6
    assert report["uv_layers"] == 0


def test_weights_transfer_to_approved_mesh_and_front_legs_can_separate(tmp_path):
    corrected = tmp_path / "corrected.blend"
    colored = tmp_path / "colored.blend"
    mirrored = tmp_path / "mirrored.blend"
    run_blender("prepare_unirig_review.py", RIGGED, APPROVED, corrected)
    run_blender("transfer_unirig_skin_to_mobile.py", corrected, APPROVED, colored)
    transfer = json.loads(colored.with_suffix(".json").read_text())
    assert transfer["vertices"] == transfer["weighted_vertices"] == 7_323
    assert transfer["triangles"] == 14_958
    assert transfer["uv_layers"] == transfer["materials"] == 1
    assert transfer["shape_keys"] == ["Basis", "Breathe"]
    assert transfer["discarded_weight_for_four_influence_limit"] == 0
    assert transfer["max_weight_spread_across_corners"] < 1e-8

    run_blender("mirror_unirig_front_leg.py", colored, mirrored)
    mirror = json.loads(mirrored.with_suffix(".json").read_text())
    assert mirror["bones"] == 26
    assert mirror["max_influences"] <= 4
    assert all(count > 0 for count in mirror["reassigned_vertices"].values())
    assert mirror["weight_sum_min"] > 0.999


def test_tail_chain_wags_without_moving_head(tmp_path):
    candidate = tmp_path / "tail.blend"
    mirrored = CANDIDATES / "trellis2-forest-spirit-unirig-mirrored-front-v1.blend"
    run_blender("graft_unirig_tail.py", mirrored, APPROVED, candidate)
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert report["bones"] == 30
    assert report["tail_bones"] == ["tail_1", "tail_2", "tail_3", "tail_4"]
    assert report["tail_weighted_vertices"] > 2_000
    assert report["max_influences"] <= 4
    assert report["weight_sum_min"] > 0.999
    assert report["weight_sum_max"] < 1.001
    assert 0.01 < report["tail_region_max_displacement_m"] < 0.15
    assert report["head_region_max_displacement_m"] < 0.001


def test_planted_crouch_probe_identifies_skinning_limit(tmp_path):
    candidate = tmp_path / "planted_crouch.blend"
    rig = CANDIDATES / "trellis2-forest-spirit-unirig-tail-v1.blend"
    run_blender("probe_unirig_planted_crouch.py", rig, candidate)
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert set(report["feet"]) == {"front_l", "front_r", "hind_l", "hind_r"}
    initial = report["measurements"]["1"]
    crouched = report["measurements"]["20"]
    assert 0.079 < initial["root_world_z"] - crouched["root_world_z"] < 0.081
    assert max(crouched["ankle_error_m"].values()) < 0.001
    assert report["status"] == "visual_probe_only"


def test_elbow_weight_transition_experiment_stays_a_review_candidate(tmp_path):
    candidate = tmp_path / "elbow.blend"
    rig = CANDIDATES / "trellis2-forest-spirit-unirig-tail-v1.blend"
    run_blender("smooth_unirig_elbow_weights.py", rig, candidate)
    report = json.loads(candidate.with_suffix(".json").read_text())
    assert report["changed_vertices"]["front_l"] > 0
    assert report["changed_vertices"]["front_r"] > 0
    assert report["max_influences"] <= 4
    assert report["weight_sum_min"] > 0.999
    assert report["weight_sum_max"] < 1.001
    assert report["status"] == "visual_review_only"


def test_fox_skin_donor_preserves_rest_appearance_but_only_small_motion_is_reviewed(tmp_path):
    rig = CANDIDATES / "trellis2-forest-spirit-unirig-tail-v1.blend"
    fox = ROOT / "art/forest01/fox-base/fox-original.glb"
    bound = tmp_path / "fox_bound.blend"
    bent = tmp_path / "fox_bent.blend"
    run_blender("probe_fox_surface_deform.py", rig, fox, bound)
    binding = json.loads(bound.with_suffix(".json").read_text())
    assert binding["bound"]
    assert binding["forest_vertices"] == 7_323
    assert binding["forest_materials"] == binding["forest_uv_layers"] == 1
    assert binding["fox_bones"] == 40
    assert binding["rest_max_displacement_m"] < 1e-4
    assert binding["fox_action_assigned"] is False

    run_blender("probe_fox_donor_limb.py", bound, bent)
    deformation = json.loads(bent.with_suffix(".json").read_text())
    assert deformation["front_region_max_displacement_m"] > 0.005
    assert deformation["head_region_max_displacement_m"] < 0.001
    assert deformation["status"] == "small_motion_review_only"
