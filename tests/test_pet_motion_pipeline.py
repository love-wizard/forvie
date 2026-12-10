"""Verify the reusable motion recipe against the shipped Forest Spirit rig."""

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v9-earfix-visible.blend"
PROFILE = ROOT / "art/forest01/motion-profile-v1.json"
RECIPE = ROOT / "art/shared/quadruped-companion-motions-v1.json"
REFERENCE = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-action-library-v1.blend"
COMPILER = ROOT / "script/compile-pet-motions.py"
COMPARATOR = ROOT / "script/compare-pet-motions.py"
RENDERER = ROOT / "script/render-pet-motion-review.py"


def test_split_face_atlas_retains_shipped_skin_deformation(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    candidate = tmp_path / "split-face.blend"
    source = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
    atlas = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3.blend"
    scripts = ROOT / "art/forest01/candidates/expression-eye-v1"
    aligned = run_blender(blender, scripts / "align_face_atlas_skin.py",
                          source, atlas, candidate)
    assert aligned.returncode == 0, aligned.stdout + aligned.stderr
    alignment = json.loads(candidate.with_suffix(".json").read_text())
    assert alignment["matched_triangles"] == 14_958
    assert alignment["bones"] == 31
    assert alignment["meshes"]["WB_FS_continuous_face_panel"]["vertices"] == 149

    parity_path = tmp_path / "parity.json"
    compared = run_blender(blender, scripts / "compare_face_atlas_deformation.py",
                           source, candidate, parity_path)
    assert compared.returncode == 0, compared.stdout + compared.stderr
    parity = json.loads(parity_path.read_text())
    assert parity["frames"] == [1, 61, 121, 181, 241]
    assert parity["max_world_position_error_m"] < 0.0001
    assert parity["status"] == "deformation_parity_pass"


def test_split_face_atlas_can_adopt_changed_rest_rig(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    scripts = ROOT / "art/forest01/candidates/expression-eye-v1"
    source = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend"
    atlas = scripts / "face-atlas-v4-v10-skin.blend"
    candidate = tmp_path / "split-face-v13.blend"
    aligned = run_blender(blender, scripts / "align_face_atlas_skin.py",
                          source, atlas, candidate, "--adopt-rig")
    assert aligned.returncode == 0, aligned.stdout + aligned.stderr
    alignment = json.loads(candidate.with_suffix(".json").read_text())
    assert alignment["adopted_source_rig"] is True
    assert alignment["matched_triangles"] == 14_958
    assert alignment["meshes"]["WB_FS_v1.0_continuous_mobile_probe"]["changed"] > 0

    parity_path = tmp_path / "v13-parity.json"
    compared = run_blender(blender, scripts / "compare_face_atlas_deformation.py",
                           source, candidate, parity_path)
    assert compared.returncode == 0, compared.stdout + compared.stderr
    assert json.loads(parity_path.read_text())["max_world_position_error_m"] < 0.0001


def test_blink_preview_usdz_material_slot_contract():
    usdcat = shutil.which("usdcat")
    if not usdcat:
        pytest.skip("usdcat is unavailable")
    directory = ROOT / "art/forest01/candidates/expression-eye-v1"
    order = []
    for name in ("neutral", "closed"):
        result = subprocess.run(
            [usdcat, str(directory / f"face-atlas-v4-v10-{name}.usdz")],
            capture_output=True, text=True, check=True,
        )
        meshes = re.findall(r'def Mesh "([^"]+)"', result.stdout)
        assert len(meshes) == 2
        order.append(["face" if "face_panel" in mesh else "body" for mesh in meshes])
    assert order == [["face", "body"], ["body", "face"]]


def test_shipped_pet_uses_verified_split_face_and_closed_texture():
    candidate = ROOT / "art/forest01/candidates/expression-eye-v1"
    shipped = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
    with zipfile.ZipFile(shipped) as archive:
        assert "textures/WB-mobile-nearest-color.png" in archive.namelist()
        assert "textures/WB-forest-spirit-face-atlas.png" in archive.namelist()
        with zipfile.ZipFile(candidate / "face-atlas-v4-v10-neutral.usdz") as approved:
            assert archive.read("textures/WB-forest-spirit-face-atlas.png") == approved.read(
                "textures/WB-forest-spirit-face-atlas.png"
            )
    closed = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritFaceClosed.png"
    assert closed.read_bytes() == (candidate / "closed-eye-registered-v1.png").read_bytes()
    original = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix-main.usdz"
    reference = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritV10ReferencePreview.usdz"
    assert reference.read_bytes() == original.read_bytes()


def test_eye_probe_renders_split_face_with_alternate_texture(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    candidate = ROOT / "art/forest01/candidates/expression-eye-v1"
    prefix = tmp_path / "closed-face"
    result = run_blender(
        blender, ROOT / "art/forest01/candidates/render_trellis_eye_probe.py",
        candidate / "face-atlas-v4-v10-skin.blend", prefix, "character_front",
        f"--face-texture={candidate / 'closed-eye-registered-v1.png'}",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    rendered = tmp_path / "closed-face-source.png"
    assert rendered.is_file() and rendered.stat().st_size > 100_000


def test_back_pat_candidate_has_grounded_paws_and_neutral_recovery(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "back-pat.blend"
    result = run_blender(
        blender, ROOT / "art/forest01/candidates/interaction-back-v1/build_back_pat.py",
        ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-recipe-actions-v11-earfix-visible.blend",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["action"] == "WB_FS_v1.0_BackPat"
    assert report["bones"] == 31
    assert report["frames"] == [1, 53]
    assert report["leaf_peak_displacement_m"] > 0.005
    assert report["paw_drift_m"] < 0.001
    assert report["seam_m"] < 0.001
    assert report["status"] == "structural_pass_visual_review_pending"


def test_ear_touch_strength_and_hold_candidate_keeps_rig_and_recovery(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "ear-touch-stronger.blend"
    result = run_blender(
        blender, ROOT / "art/forest01/candidates/interaction-ear-v1/build_ear_listen.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output, "--strength", "1.7", "--hold-extra-frames", "12",
        "--hold-emphasis", "1.8",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_name(output.stem + "-motion.json").read_text())
    assert report["bones"] == 31
    assert report["frames"] == [1, 43]
    assert report["strength"] == 1.7
    assert report["hold_extra_frames"] == 12
    assert report["hold_emphasis"] == 1.8
    assert report["ear_tip_seam_m"] < 0.001
    assert report["peak_ear_tip_displacement_m"] > 0.065


def test_motion_build_rejects_a_compiler_that_exits_without_outputs(tmp_path):
    result = subprocess.run(
        [str(ROOT / "script/build-pet-motions.sh"), str(SOURCE), str(PROFILE),
         str(RECIPE), str(tmp_path / "missing.blend"), str(tmp_path / "review")],
        env={"BLENDER_BIN": "/usr/bin/true", "PATH": "/usr/bin:/bin"},
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode != 0
    assert "did not produce a Blend" in result.stderr


def test_motion_build_does_not_overwrite_recipe_with_compiler_report(tmp_path):
    recipe = tmp_path / "tail-reaction.json"
    original = '{"clips": [], "sentinel": "keep this recipe"}\n'
    recipe.write_text(original)
    result = subprocess.run(
        [str(ROOT / "script/build-pet-motions.sh"), str(SOURCE), str(PROFILE),
         str(recipe), str(tmp_path / "tail-reaction.blend"), str(tmp_path / "review")],
        env={"BLENDER_BIN": "/usr/bin/true", "PATH": "/usr/bin:/bin"},
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode != 0
    assert "compiler report would overwrite the motion recipe" in result.stderr
    assert recipe.read_text() == original
    assert not (tmp_path / "tail-reaction.blend").exists()


def test_held_tail_recipe_preserves_each_look_back_pose():
    recipe = json.loads((ROOT / "art/forest01/candidates/interaction-tail-v1/"
                         "tail-touch-held-recipe-v1.json").read_text())
    look_back_recipe = json.loads((ROOT / "art/shared/quadruped-companion-motions-v2.json").read_text())
    held_poses = {
        clip["name"]: next(row[1:5] for row in clip["keys"] if row[0] == 25)
        for clip in look_back_recipe["clips"] if clip["name"].startswith("LookBack")
    }
    assert {clip["name"] for clip in recipe["clips"]} == {
        "TailTouchHeldLeft", "TailTouchHeldRight"
    }
    for clip in recipe["clips"]:
        side = clip["name"].removeprefix("TailTouchHeld")
        assert clip["keys"][0][1:5] == held_poses[f"LookBack{side}"]
        assert clip["keys"][0][1:5] == clip["keys"][-1][1:5]
        assert all(row[1:5] == clip["keys"][0][1:5] for row in clip["keys"])
        assert len({(row[-2], row[-1]) for row in clip["keys"]}) > 4


def test_raise_paw_candidate_lifts_one_paw_without_moving_support_paws(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "paw-audit.json"
    result = run_blender(
        blender, ROOT / "script/audit-paw-raise.py",
        ROOT / "art/forest01/candidates/interaction-paw-v1/raise-paw-v3.blend",
        PROFILE, "front_r_paw", output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.read_text())
    assert report["raised_paw"] == "front_r_paw"
    assert report["peak_height_m"] >= 0.07
    assert max(report["support_paw_drift_m"].values()) <= 0.002
    assert report["return_error_m"] <= 0.001


def test_raise_paw_screen_audit_exposes_support_overlap(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    reports = {}
    for version in (3, 6):
        output = tmp_path / f"paw-v{version}-screen.json"
        result = run_blender(
            blender, ROOT / "script/audit-paw-screen.py",
            ROOT / f"art/forest01/candidates/interaction-paw-v1/raise-paw-v{version}.blend",
            PROFILE, f"WB_FS_v1.0_RaisePawV{version}", "threequarter", output,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        reports[version] = json.loads(output.read_text())
    assert reports[6]["world_lift_m"] > reports[3]["world_lift_m"] + 0.1
    assert reports[6]["screen_lift_fraction"] > reports[3]["screen_lift_fraction"]
    assert reports[6]["screen_separation_from_supports"]["hind_l_paw"] < 0.06


def test_mouth_probe_offsets_cut_without_changing_rig(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "mouth-probe.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-mouth-v1/build_mouth_open.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output, "--project-lip-uv", "--ray-lip-uv", "--center-y", "-0.10",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["center_y"] == -0.10
    assert report["lip_uv_mode"] == "front_ray"
    assert report["bones"] == 31
    assert report["shape_keys"] == ["Basis", "Breathe", "MouthOpen"]
    assert report["mouth_boundary_vertices"] >= 8
    assert report["status"] == "visual_candidate_only"


def test_mouth_probe_records_uniform_uv_and_overlap_config(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "mouth-cream.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-mouth-v1/build_mouth_open.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output, "--center-y", "-0.10", "--lip-cream-uv", "--overlap-lips",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["lip_uv_mode"] == "cream_sample"
    assert report["neutral_lip_overlap"] is True
    assert report["shape_keys"] == ["Basis", "Breathe", "MouthOpen"]
    assert report["bones"] == 31
    assert report["status"] == "visual_candidate_only"


def test_mouth_probe_builds_connected_lip_ring_candidate(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "mouth-lip-ring.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-mouth-v1/build_mouth_open.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output, "--center-y", "-0.10", "--lip-cream-uv", "--overlap-lips",
        "--smooth-lip-ring",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["smooth_lip_ring_vertices"] == report["mouth_boundary_vertices"]
    assert report["bones"] == 31
    assert report["shape_keys"] == ["Basis", "Breathe", "MouthOpen"]
    assert report["status"] == "visual_candidate_only"


def test_mouth_probe_can_sample_lower_visible_layer(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "mouth-lower.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-mouth-v1/build_mouth_open.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output, "--center-y", "-0.10", "--center-z", "0.070",
        "--front-min-x", "0.25", "--opening-width", "0.020",
        "--opening-height", "0.006", "--lip-cream-uv", "--overlap-lips",
        "--smooth-lip-ring", "--surface-lip-uv",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["center_z"] == 0.070
    assert report["front_min_x"] == 0.25
    assert report["surface_lip_uv"] is True
    assert report["mouth_boundary_vertices"] >= 8
    assert report["bones"] == 31
    assert report["status"] == "visual_candidate_only"


def test_front_leg_flex_rig_preserves_neutral_mesh(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "flex-rig.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/locomotion-v1/build_flex_rig.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["triangles"] == 14_958
    assert report["max_neutral_mesh_change_m"] < 1e-5
    assert all(0.88 < ratio < 0.94
               for ratio in report["front_leg_extension_ratios"].values())
    assert report["status"] == "visual_candidate_only"


def test_four_leg_flex_rig_preserves_neutral_mesh_and_hind_reach(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "four-leg-flex.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "art/forest01/candidates/locomotion-v1/build_flex_rig.py"),
         "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"),
         str(output), "--elbow-back-m", "0.08", "--hind-knee-forward-m", "0.04"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["hind_knee_forward_m"] == 0.04
    assert report["max_neutral_mesh_change_m"] < 1e-5
    assert all(0.90 < report["front_leg_extension_ratios"][name] < 0.94
               for name in ("hind_l", "hind_r"))
    assert report["bones"] == 31
    assert report["triangles"] == 14_958


def test_trot_on_four_leg_flex_has_short_flight_and_planted_ik(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "trot.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/build-looping-gait.py"), "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend"),
         str(ROOT / "art/forest01/run-gait-profile-v3.json"), str(output)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["frames"] == [1, 25]
    assert report["loop_seam_m"] == report["mesh_loop_seam_m"] == 0
    assert report["max_ankle_error_m"] < 0.002
    assert report["airborne_frames"] == [8, 9, 20, 21]
    assert report["lowest_mesh_z_m"] >= -0.515
    assert report["status"] == "editable_run_loop_visual_review_required"


def test_bound_run_dynamics_keep_loop_and_ik_valid_without_approving_visuals(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "bound.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/build-looping-gait.py"), "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend"),
         str(ROOT / "art/forest01/run-gait-profile-v6.json"), str(output)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["loop_seam_m"] == report["mesh_loop_seam_m"] == 0
    assert report["max_ankle_error_m"] < 0.002
    assert report["airborne_frames"] == [8, 9, 10, 20, 21, 22]
    assert report["run_dynamics"]["flight_pitch_degrees"] == 8.0
    assert report["max_lift_m"]["front_l"] > 0.11
    assert report["status"] == "editable_run_loop_visual_review_required"


def test_double_flight_run_has_distinct_gather_and_extension_poses(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "double-flight.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/build-looping-gait.py"), "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend"),
         str(ROOT / "art/forest01/run-gait-profile-v8.json"), str(output)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    gather, extension = report["flight_apex_paw_offsets"]
    assert gather["frame"] == 9 and extension["frame"] == 21
    assert extension["paw_x_from_rest_m"]["front_l"] - gather["paw_x_from_rest_m"]["front_l"] > 0.20
    assert gather["paw_x_from_rest_m"]["hind_l"] - extension["paw_x_from_rest_m"]["hind_l"] > 0.15
    assert report["airborne_frames"] == [8, 9, 10, 20, 21, 22]
    assert report["max_ankle_error_m"] < 0.002
    assert report["loop_seam_m"] == report["mesh_loop_seam_m"] == 0


def test_run_travel_review_keeps_whole_character_in_fixed_camera(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    prefix = tmp_path / "run-travel"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/render-travel-gait-review.py"), "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/run-trot-v3-flex.blend"),
         str(ROOT / "art/forest01/run-gait-profile-v3.json"),
         str(ROOT / "art/forest01/candidates/locomotion-v1/run-trot-v3-flex-contact.json"),
         str(prefix)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    frames = sorted(tmp_path.glob("run-travel-*.png"))
    assert len(frames) == 73
    assert frames[0].stat().st_size > 10_000
    assert frames[-1].stat().st_size > 10_000
    assert frames[0].read_bytes() != frames[-1].read_bytes()


def test_flex_pose_plants_front_wrists_without_chest_tear(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    review = tmp_path / "flex-review"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/locomotion-v1/probe_flex_pose.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v12-flex-rig.blend",
        review, "--no-pole", "--all-legs",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads((review / "report.json").read_text())
    assert abs(report["measured_world_root_drop_m"] - 0.035) < 0.0001
    assert all(error < 0.001 for error in report["front_wrist_target_error_m"].values())
    assert all(error < 0.001 for error in report["hind_wrist_target_error_m"].values())
    assert all(0.01 < shift < 0.04 for shift in report["front_elbow_shift_m"].values())
    assert report["max_chest_edge_stretch_ratio"] < 1.4
    assert len(list(review.glob("*.png"))) == 4


def test_jump_probe_bakes_vertical_airtime_and_ground_contacts(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "jump.blend"
    review = tmp_path / "jump-review"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/locomotion-v1/build_jump_flex.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v12-flex-rig.blend",
        output, review, "--crouch-scale", "0.5", "--tuck-scale", "1.0",
        "--air-fold-m", "0.06", "--contact-correct",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert (report["frames"], report["fps"]) == (36, 30)
    assert (report["bones"], report["triangles"]) == (31, 14_958)
    samples = report["samples"]
    assert abs(samples["15"]["root_z_m"] - 0.22) < 0.001
    for frame in ("1", "5", "29", "36"):
        assert all(abs(z + 0.48) < 0.003
                   for z in samples[frame]["toes_z_m"].values())
    assert min(samples["15"]["toes_z_m"].values()) > -0.28
    assert len(list(review.glob("*.png"))) == 10
    assert report["status"] == "visual_candidate_only"


def test_four_leg_flex_jump_restores_hind_landing_contact(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "jump-four-leg.blend"
    review = tmp_path / "jump-four-leg-review"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/locomotion-v1/build_jump_flex.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend",
        output, review, "--crouch-scale", "0.5", "--tuck-scale", "1.7",
        "--air-fold-m", "0.10", "--secondary", "--contact-correct",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    landing = report["samples"]["29"]
    assert max(landing["wrist_error_m"].values()) < 0.001
    assert max(abs(z + 0.48) for z in landing["toes_z_m"].values()) < 0.001
    assert len(list(review.glob("*.png"))) == 10
    assert report["status"] == "visual_candidate_only"


def test_directional_jump_holds_support_paws_and_staggers_landing(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "directional-jump.blend"
    review = tmp_path / "directional-review"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "art/forest01/candidates/locomotion-v1/build_directional_jump.py"),
         "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend"),
         str(output), str(review)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert (report["frames"], report["fps"]) == (36, 30)
    assert report["baked_action_frame_range"] == [1.0, 36.0]
    assert report["pose_variant"] == "v8-balanced-airborne-limbs"
    assert report["max_bake_mesh_delta_m"] < 1e-5
    assert (report["bones"], report["triangles"]) == (31, 14_958)
    assert abs(report["horizontal_travel_m"] - 0.48) < 1e-6
    assert report["max_wrist_error_m"] < 0.001
    assert report["max_floor_penetration_m"] < 0.001
    assert max(max(span.values()) for span in report["contact_toe_x_range_m"].values()) < 0.001
    samples = report["samples"]
    assert abs(samples["8"]["toes_z_m"]["hind_l"] + 0.48) < 0.001
    assert samples["16"]["toes_z_m"]["hind_l"] > -0.2
    assert abs(samples["24"]["toes_z_m"]["front_l"] + 0.48) < 0.001
    assert samples["24"]["toes_z_m"]["hind_l"] > -0.4
    assert abs(samples["27"]["toes_z_m"]["hind_l"] + 0.48) < 0.001
    assert len(list(review.glob("frame-*.png"))) == 10
    assert report["status"] == "visual_candidate_only"


def test_directional_leap_variant_preserves_contact_and_reaches_forward(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "directional-leap.blend"
    review = tmp_path / "directional-leap-review"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "art/forest01/candidates/locomotion-v1/build_directional_jump.py"),
         "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend"),
         str(output), str(review), "v9-leap"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["pose_variant"] == "v9-leap"
    assert report["baked_action_frame_range"] == [1.0, 36.0]
    assert report["max_bake_mesh_delta_m"] < 1e-5
    assert report["max_wrist_error_m"] < 0.001
    assert report["max_floor_penetration_m"] < 0.001
    assert max(max(span.values()) for span in report["contact_toe_x_range_m"].values()) < 0.001
    samples = report["samples"]
    assert samples["16"]["toes_z_m"]["front_l"] > -0.1
    assert samples["16"]["toes_z_m"]["hind_l"] > -0.25
    assert abs(samples["24"]["toes_z_m"]["front_l"] + 0.48) < 0.001
    assert abs(samples["27"]["toes_z_m"]["hind_l"] + 0.48) < 0.001
    assert len(list(review.glob("frame-*.png"))) == 10
    assert report["status"] == "visual_candidate_only"


def test_usd_joint_pose_export_preserves_all_jump_frames_and_joint_order(tmp_path):
    source = (ROOT / "art/forest01/candidates/locomotion-v1/bind-migration-v1/"
              "forest-spirit-v13-full-jump-v9.usdz")
    output = tmp_path / "jump-poses.json"
    result = subprocess.run(
        [sys.executable, str(ROOT / "script/export-usd-joint-poses.py"),
         str(source), str(output), "WB_FS_v1_0_DirectionalJumpCandidate"],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    poses = json.loads(output.read_text())
    assert len(poses["joints"]) == 31
    assert poses["joints"][0] == "root"
    assert [frame["frame"] for frame in poses["frames"]] == list(range(1, 37))
    assert all(len(frame["rotationsWXYZ"]) == len(frame["translationsXYZ"]) == 31
               for frame in poses["frames"])
    root_start = poses["frames"][0]["translationsXYZ"][0]
    root_peak = poses["frames"][15]["translationsXYZ"][0]
    root_end = poses["frames"][-1]["translationsXYZ"][0]
    assert max(abs(a - b) for a, b in zip(root_start, root_peak)) > 0.1
    assert max(abs(a - b) for a, b in zip(root_start, root_end)) > 0.4
    assert poses["status"] == "diagnostic_only"


def test_usd_joint_pose_export_uses_run_stage_frame_range_and_rate(tmp_path):
    source = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritRunBoundPreview.usdz"
    output = tmp_path / "run-poses.json"
    result = subprocess.run(
        [sys.executable, str(ROOT / "script/export-usd-joint-poses.py"),
         str(source), str(output), "WB_FS_v1_0_RunBound_v16_flight_paws_candidate_baked"],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    poses = json.loads(output.read_text())
    assert poses["fps"] == 30
    assert [frame["frame"] for frame in poses["frames"]] == list(range(1, 26))
    assert len(poses["joints"]) == 31
    front = next(index for index, name in enumerate(poses["joints"])
                 if name.endswith("front_l_upper"))
    start = poses["frames"][0]["rotationsWXYZ"][front]
    gathered = poses["frames"][8]["rotationsWXYZ"][front]
    assert max(abs(a - b) for a, b in zip(start, gathered)) > 0.1


def test_static_mesh_sequence_bakes_distinct_run_frames(tmp_path):
    blender = shutil.which("blender")
    source = ROOT / "art/forest01/candidates/locomotion-v1/run-fold-v21-baked.blend"
    if not blender or not source.exists():
        pytest.skip("local Blender run candidate unavailable")
    target = tmp_path / "two-frames.usdz"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(ROOT / "script/export-pet-mesh-sequence.py"), "--",
         str(source), str(target), "1,13"],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["mesh_names"] == ["PetFrame_001", "PetFrame_013"]
    assert report["vertices_per_frame"] == [7323, 7323]
    assert report["triangles_per_frame"] == [14958, 14958]
    assert report["max_displacement_from_first_m"][1] > 0.03
    checker = subprocess.run(["usdchecker", "--arkit", str(target)],
                             capture_output=True, text=True, timeout=30)
    assert checker.returncode == 0, checker.stdout + checker.stderr


def test_four_influence_fit_reduces_jump_skin_error(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = ROOT / "art/forest01/candidates/locomotion-v1/jump-directional-v6.blend"
    deformation_report = tmp_path / "deformation.json"
    audit = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/audit-pet-deformation.py"), "--", str(source),
         str(deformation_report), "1", "16"],
        capture_output=True, text=True, timeout=30,
    )
    assert audit.returncode == 0, audit.stdout + audit.stderr
    deformation = json.loads(deformation_report.read_text())
    assert deformation["component_count"] == 1
    assert deformation["stretch_over_2"] >= 70
    assert deformation["max_stretch_ratio"] > 2.9
    reports = []
    for script, name in (
        ("limit-pet-skin-influences.py", "naive"),
        ("fit-four-influence-pet-skin.py", "fitted"),
    ):
        output = tmp_path / f"{name}.blend"
        report_path = tmp_path / f"{name}.json"
        result = subprocess.run(
            [blender, "--python-exit-code", "1", "-b", "--python",
             str(ROOT / "script" / script), "--", str(source), str(output),
             str(report_path)], capture_output=True, text=True, timeout=120,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert output.is_file() and report_path.is_file()
        reports.append(json.loads(report_path.read_text()))
    naive, fitted = reports
    assert naive["max_original_influences"] == 12
    assert naive["changed_vertices"] == fitted["changed_vertices"] == 3412
    assert fitted["max_output_influences"] <= 4
    assert fitted["max_mesh_delta_m"]["delta_m"] < 0.025
    assert fitted["max_mesh_delta_m"]["delta_m"] < naive["max_mesh_delta_m"]["delta_m"] / 2


def test_four_influence_review_main_exports_with_matching_jump_bind(tmp_path):
    blender = shutil.which("blender")
    if not blender or not shutil.which("usdzip") or not shutil.which("usdchecker"):
        pytest.skip("Blender and OpenUSD CLI are required")
    base = ROOT / "art/forest01/candidates/locomotion-v1"
    output = tmp_path / "four-fit-main.usdz"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/export-pet-skin-review-main.py"), "--",
         str(base / "jump-directional-v6-four-fit.blend"),
         str(base / "forest-spirit-v13-flex-four-rig.blend"), str(output)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 1000
    assert json.loads(output.with_suffix(".json").read_text())["frame_range"] == [1, 241]
    validation = subprocess.run(["usdchecker", "--arkit", str(output)],
                                capture_output=True, text=True, timeout=30)
    assert validation.returncode == 0, validation.stdout + validation.stderr
    compatibility = subprocess.run(
        [sys.executable, str(ROOT / "script/audit-usdz-skeleton-compat.py"),
         str(output), str(base / "bind-migration-v1/forest-spirit-v13-directional-jump-v6.usdz"),
         str(tmp_path / "compat.json")], capture_output=True, text=True, timeout=30,
    )
    assert compatibility.returncode == 0, compatibility.stdout + compatibility.stderr
    assert json.loads((tmp_path / "compat.json").read_text())["binding_compatible"] is True


def test_directional_jump_review_reuses_fixed_scene_for_threequarter_view(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    review = tmp_path / "threequarter"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "art/forest01/candidates/locomotion-v1/render_jump_continuous.py"),
         "--",
         str(ROOT / "art/forest01/candidates/locomotion-v1/jump-directional-v6.blend"),
         str(review), "--existing-review-scene", "--view", "threequarter",
         "--frames", "1,16,24"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert {path.name for path in review.glob("frame-*.png")} == {
        "frame-001.png", "frame-016.png", "frame-024.png"
    }
    assert all(path.stat().st_size > 100_000 for path in review.glob("*.png"))


def test_published_action_merge_and_rest_bone_retarget_preserve_mesh(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    merged = tmp_path / "published-on-current-rig.blend"
    merge = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/merge-pet-actions-onto-rig.py"), "--",
         str(ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-action-library-v1.blend"),
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"),
         str(merged), "Nod,LiftIn,LiftOut"],
        capture_output=True, text=True, timeout=120,
    )
    assert merge.returncode == 0, merge.stdout + merge.stderr
    assert merged.is_file() and merged.stat().st_size > 0
    merged_report = json.loads(merged.with_suffix(".json").read_text())
    assert set(merged_report["actions"]) == {
        "WB_FS_v1.0_Nod", "WB_FS_v1.0_LiftIn", "WB_FS_v1.0_LiftOut"
    }
    output = tmp_path / "retargeted-lifts.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/retarget-pet-actions-by-deform.py"), "--",
         str(merged),
         str(ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v13-flex-four-rig.blend"),
         str(output), "Nod,LiftIn,LiftOut"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert (report["bones"], report["vertices"]) == (31, 7_323)
    assert set(report["clips"]) == {"Nod", "LiftIn", "LiftOut"}
    assert report["clips"]["Nod"]["frame_range"] == [1.0, 61.0]
    for name in ("LiftIn", "LiftOut"):
        assert report["clips"][name]["frame_range"] == [1.0, 31.0]
    for clip in report["clips"].values():
        assert clip["max_evaluated_vertex_delta_m"] < 1e-5


def test_preview_action_can_merge_onto_split_face_before_retarget(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    merged = tmp_path / "split-face-with-listen.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/merge-pet-actions-onto-rig.py"), "--",
         str(ROOT / "art/forest01/candidates/expression-listen-v1/listen-direction-v7.blend"),
         str(ROOT / "art/forest01/candidates/expression-sleepy-v1/forest-spirit-sleepy-split-face-v1.blend"),
         str(merged), "ListenDirectionV7"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(merged.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["vertices"] == 7_234
    assert report["actions"]["WB_FS_v1.0_ListenDirectionV7"] == [1.0, 79.0]
    retargeted = tmp_path / "v13-listen.blend"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/retarget-pet-actions-by-deform.py"), "--",
         str(merged),
         str(ROOT / "art/forest01/candidates/locomotion-v1/bind-migration-v2/forest-spirit-v13-split-face.blend"),
         str(retargeted), "ListenDirectionV7"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    parity = json.loads(retargeted.with_suffix(".json").read_text())
    assert parity["clips"]["ListenDirectionV7"]["max_evaluated_vertex_delta_m"] < 1e-5


def test_action_only_export_selects_named_action_from_multi_action_mother(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "curious.usdc"
    result = subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/export-pet-action-only.py"), "--",
         str(ROOT / "art/forest01/candidates/expression-sleepy-v1/forest-spirit-sleepy-split-face-v1.blend"),
         "WB_FS_v1.0_CuriousLook", str(output)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file()
    usd = subprocess.check_output(["usdcat", str(output)], text=True)
    assert 'def SkelAnimation "WB_FS_v1_0_CuriousLook"' in usd


def test_smile_probe_preserves_neutral_topology_and_renders(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "smile.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-mouth-v1/build_smile_probe.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["shape_keys"] == ["Basis", "Breathe", "Smile"]
    assert report["triangles"] == 14_958
    assert report["bones"] == 31
    assert report["vertices_changed"] > 20
    assert 0.005 < report["max_displacement_m"] < 0.02
    review = tmp_path / "smile-review"
    rendered = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-mouth-v1/render_mouth_open.py",
        output, review, "--key", "Smile",
    )
    assert rendered.returncode == 0, rendered.stdout + rendered.stderr
    assert len(list(review.glob("smile-*.png"))) == 6


def test_paired_lid_probe_preserves_original_face_and_renders_three_states(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "paired-lids.blend"
    review = tmp_path / "review"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-eye-v1/build_upper_lid_sweep.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output, review, "--paired-lids",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["paired_lids"] is True
    assert report["bones"] == 31
    assert report["body_triangles"] == 14_958
    assert report["body_shape_keys"] == ["Basis", "Breathe"]
    assert {(eye["name"], eye["segment"]) for eye in report["eyes"]} == {
        (name, segment) for name in ("outer", "frontal")
        for segment in ("upper", "lower")
    }
    assert all(eye["vertices"] == 95 and eye["quads"] == 72
               for eye in report["eyes"])
    assert {image.name for image in review.glob("*.png")} == {
        "open.png", "half.png", "closed.png"
    }
    assert report["status"] == "visual_candidate_only"


def test_uniform_blink_overlay_reports_single_cheek_sample_per_eye(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "overlay.blend"
    review = tmp_path / "overlay"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/probe_mobile_blink_overlay.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output, review, "--uniform-cheek-uv", "--compact-aperture",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["uniform_cheek_uv"] is True
    assert report["compact_aperture"] is True
    assert len(report["eyes"]) == 2
    assert all(len(eye["cheek_uv"]) == 2 and eye["ray_misses"] == 0
               for eye in report["eyes"])
    assert {image.name for image in tmp_path.glob("overlay-*.png")} == {
        "overlay-open.png", "overlay-half.png", "overlay-closed.png"
    }
    assert report["status"] == "visual_probe_only"


@pytest.mark.parametrize("flag,clip_name,required_field", [
    ("--forward-ears", "ListenExpressiveV2", "ear_forward"),
    ("--targeted-ears", "ListenExpressiveV3", "ear_target"),
])
def test_listening_expression_recipe_moves_ears_without_lifting_paws(
        tmp_path, flag, clip_name, required_field):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    recipe = tmp_path / "listen.json"
    authored = subprocess.run(
        [sys.executable,
         str(ROOT / "art/forest01/candidates/expression-listen-v1/build_listen_recipe.py"),
         str(ROOT / "art/shared/quadruped-companion-motions-v3.json"),
         str(recipe), flag],
        capture_output=True, text=True, timeout=10,
    )
    assert authored.returncode == 0, authored.stdout + authored.stderr
    data = json.loads(recipe.read_text())
    assert [clip["name"] for clip in data["clips"]] == [clip_name]
    assert required_field in data["clips"][0]["fields"]
    if flag == "--targeted-ears":
        peak = data["clips"][0]["keys"][2]
        fields = data["clips"][0]["fields"]
        assert peak[fields.index("head_roll") + 1] <= 1
        assert peak[fields.index("ear_target") + 1] >= 15
    output = tmp_path / "listen.blend"
    result = run_blender(
        blender, COMPILER,
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        PROFILE, recipe, output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    clip = report["clips"][clip_name]
    assert set(clip["touched_bones"]) >= {
        "ear_l_base", "ear_l_tip", "ear_r_base", "ear_r_tip", "head", "neck"
    }
    assert clip["max_rotation_degrees"]["ear_l_base"] >= 8
    assert clip["max_paw_drift_m"] <= 0.002
    assert clip["loop_error_degrees"] <= 0.05


def test_eye_shell_audit_identifies_visible_atlas_islands(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "eye-shell.json"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-eye-v1/audit_visible_eye_shell.py",
        ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.read_text())
    assert report["triangles"] == 14_958
    assert set(report["eyes"]) == {"outer", "frontal"}
    for eye in report["eyes"].values():
        assert eye["samples"] > 400
        assert eye["visible_face_count"] > 40
        assert eye["layer_count_min"] >= 2
        assert eye["layer_count_max"] >= 3
    outer_center = next(ray for ray in report["eyes"]["outer"]["rays"]
                        if ray["u"] == ray["v"] == 0)
    frontal_center = next(ray for ray in report["eyes"]["frontal"]["rays"]
                          if ray["u"] == ray["v"] == 0)
    assert 0.70 < outer_center["layers"][0]["uv"][0] < 0.78
    assert 0.78 < frontal_center["layers"][0]["uv"][0] < 0.85


def test_tight_painted_blink_keeps_face_boundary_and_bones(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "tight-blink.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/build_mobile_painted_eye_blink_probe.py",
        ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3.blend",
        output, "--lower-radius", "0.038", "--envelope-radius", "1.10",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["lower_radius_m"] == 0.038
    assert report["envelope_radius"] == 1.10
    assert 350 < report["blink_moved_vertices"] < 500
    assert report["forehead_vertices_moved"] == 0
    assert report["boundary_vertices_unchanged"] is True
    assert report["status"] == "visual_candidate_only"


def test_single_atlas_eye_cuts_are_connected_closed_loops(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "eye-cut.json"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-eye-v1/audit_atlas_eye_cut.py",
        ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3.blend",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.read_text())
    assert report["panel_faces"] == 236
    for eye in report["eyes"].values():
        cut = next(row for row in eye if row["width_m"] == 0.050)
        assert cut["components"] == [cut["faces"]]
        assert cut["boundary_closed"] is True
        assert cut["boundary_edges"] >= 11


def test_connected_eye_ring_probe_preserves_rig_and_marks_visual_rejection(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "eye-ring.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-eye-v1/build_connected_eye_ring.py",
        ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3.blend",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["original_face_triangles"] == 236
    assert report["panel_shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["patch_shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["total_triangles"] == 15_006
    assert report["status"] == "rejected_visual_seams_and_occlusion"


def test_3d_half_eye_mask_preserves_unrelated_atlas_pixels(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3.blend"
    original = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3-color.png"
    closed = ROOT / "art/forest01/candidates/expression-eye-v1/closed-eye-registered-v1.png"
    mask = tmp_path / "half-mask.npy"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-eye-v1/build_half_eye_3d.py",
        source, mask, "0.145",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    mask_report = json.loads(mask.with_suffix(".json").read_text())
    assert 50_000 < mask_report["mask_texels"] < 70_000
    assert mask_report["lid_height_m"] == 0.145
    atlas = tmp_path / "half-eye.png"
    result = subprocess.run(
        [sys.executable,
         str(ROOT / "art/forest01/candidates/expression-eye-v1/compose_half_eye_3d.py"),
         "--", str(original), str(closed), str(mask), str(atlas)],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(atlas.with_suffix(".json").read_text())
    assert report["outside_mask_identical"] is True
    assert report["changed_texels"] > 40_000


def test_ai_closed_eye_registration_keeps_unrelated_uv_texels(tmp_path):
    output = tmp_path / "registered.png"
    result = subprocess.run(
        [sys.executable,
         str(ROOT / "art/forest01/candidates/expression-eye-v1/register_closed_eye_texture.py"),
         "--",
         str(ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3-color.png"),
         str(ROOT / "art/forest01/candidates/expression-eye-v1/ai-closed-eye-raw-v1.png"),
         str(output)],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["homography_inliers"] >= 25
    assert report["vertical_shift_pixels"] == 0
    assert report["outside_mask_identical"] is True
    assert 80_000 < report["changed_texels"] < 120_000


def test_texture_blink_probe_retains_original_face_and_mobile_budget(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "texture-blink.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/expression-eye-v1/build_texture_blink_probe.py",
        ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-face-atlas-v3.blend",
        ROOT / "art/forest01/candidates/expression-eye-v1/half-eye-3d-v2.png",
        ROOT / "art/forest01/candidates/expression-eye-v1/closed-eye-registered-v1.png",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.is_file() and output.stat().st_size > 0
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["triangles"] == 14_958
    assert report["bones"] == 31
    assert report["face_shape_keys"] == ["Basis", "Breathe"]
    assert report["neutral_mix_factors"] == [0.0, 0.0]
    assert report["status"] == "visual_candidate_only"


def test_right_ear_weight_repair_is_reproducible(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "earfix.blend"
    result = run_blender(
        blender,
        ROOT / "art/forest01/candidates/repair_mobile_right_ear_weights.py",
        ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v2.blend",
        output,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["vertices_changed"] == 451
    assert report["weight_transferred"] > 125
    assert report["rest_vertices_unchanged"]


def test_shipped_model_keeps_approved_texture_path():
    app_asset = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
    original = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-nearest-color-v2.usdz"
    with zipfile.ZipFile(app_asset) as current, zipfile.ZipFile(original) as approved:
        texture = "textures/WB-mobile-nearest-color.png"
        assert texture in current.namelist()
        assert current.read(texture) == approved.read(texture)
        assert all(" " not in name for name in current.namelist())


def run_blender(blender, script, *arguments):
    return subprocess.run(
        [blender, "-b", "--python", str(script), "--", *map(str, arguments)],
        capture_output=True, text=True, timeout=120,
    )


def test_recipe_actions_match_existing_animation_frame_by_frame(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "recipe-actions.blend"
    result = run_blender(blender, COMPILER, SOURCE, PROFILE, RECIPE, output)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["triangles"] == 14_958
    assert set(report["clips"]) == {
        "PetLean", "Nod", "HeadShake", "TailWag", "CuriousLook",
        "EarFlick", "LiftIn", "LiftOut"
    }
    for clip in report["clips"].values():
        assert len(clip["review_frames"]) >= 3
        assert len(clip["touched_bones"]) >= (3 if clip is report["clips"]["EarFlick"] else 4)
        if clip["role"] == "planted_loop":
            assert clip["loop_error_degrees"] <= 0.05
            assert clip["max_paw_drift_m"] <= 0.002
            assert all(sample["vertices_below_ground_allowance"] == 0
                       for sample in clip["samples"].values())
    assert report["status"] == "structural_pass_visual_review_required"
    assert report["clips"]["CuriousLook"]["max_rotation_degrees"]["head"] > 10
    ear = report["clips"]["EarFlick"]["max_rotation_degrees"]
    assert ear["ear_l_base"] > 10
    assert ear["ear_l_tip"] > 7
    assert 6 < ear["ear_r_base"] < 8
    assert ear["ear_r_tip"] > 10
    assert "head" not in ear
    protected = report["clips"]["EarFlick"]["protected_region_displacement_m"]
    assert set(protected) == {"right_face", "right_temple", "right_forehead_seam"}
    assert all(max(region.values()) <= 0.0005 for region in protected.values())
    assert len(protected["right_temple"]) == 11

    ear_audit = tmp_path / "ear-audit.json"
    audited = run_blender(
        blender, ROOT / "script/audit-ear-face-motion.py", output, ear_audit
    )
    assert audited.returncode == 0, audited.stdout + audited.stderr
    ear_frames = json.loads(ear_audit.read_text())["outer_right_ear_displacement_m"]
    assert ear_frames["43"] >= 0.012
    assert ear_frames["61"] <= 0.0005

    parity_path = tmp_path / "parity.json"
    comparison = run_blender(
        blender, COMPARATOR, output, REFERENCE, PROFILE, parity_path
    )
    assert comparison.returncode == 0, comparison.stdout + comparison.stderr
    parity = json.loads(parity_path.read_text())
    assert parity["status"] == "parity_pass_existing_actions_only"
    assert parity["new_clips_without_reference"] == [
        "WB_FS_v1.0_CuriousLook", "WB_FS_v1.0_EarFlick"
    ]
    assert sum(item["frames_compared"] for item in parity["clips"].values()) == 336
    assert all(item["max_rotation_difference_degrees"] < 0.05
               for item in parity["clips"].values())

    review_dir = tmp_path / "review"
    rendered = run_blender(
        blender, RENDERER, output, PROFILE, RECIPE, review_dir,
        "CuriousLook,EarFlick",
    )
    assert rendered.returncode == 0, rendered.stdout + rendered.stderr
    manifest = json.loads((review_dir / "manifest.json").read_text())
    assert len(manifest["images"]) == 16
    assert {item["view"] for item in manifest["images"]} == {"front", "side"}
    assert all(Path(item["path"]).exists() for item in manifest["images"])
    assert manifest["lighting"] == "standard"

    unlit_dir = tmp_path / "unlit-review"
    unlit = run_blender(
        blender, RENDERER, output, PROFILE, RECIPE, unlit_dir,
        "CuriousLook", "--unlit",
    )
    assert unlit.returncode == 0, unlit.stdout + unlit.stderr
    unlit_manifest = json.loads((unlit_dir / "manifest.json").read_text())
    assert unlit_manifest["lighting"] == "unlit"
    assert len(unlit_manifest["images"]) == 8
    assert all(Path(item["path"]).exists() for item in unlit_manifest["images"])

    quarter_dir = tmp_path / "quarter-review"
    quarter = run_blender(
        blender, RENDERER, output, PROFILE, RECIPE, quarter_dir,
        "CuriousLook", "--views=threequarter",
    )
    assert quarter.returncode == 0, quarter.stdout + quarter.stderr
    quarter_manifest = json.loads((quarter_dir / "manifest.json").read_text())
    assert len(quarter_manifest["images"]) == 4
    assert {item["view"] for item in quarter_manifest["images"]} == {"threequarter"}
    assert all(Path(item["path"]).is_file() for item in quarter_manifest["images"])


def test_profile_tuning_reuses_recipe_and_floor_gate_catches_bad_setup(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    profile = json.loads(PROFILE.read_text())
    profile["asset_prefix"] = "WB_TEST_v1.0"
    profile["channel_scale"] = {"tail_sway": 0.5}
    tuned_path = tmp_path / "tuned-profile.json"
    tuned_path.write_text(json.dumps(profile))
    output = tmp_path / "tuned-actions.blend"
    result = run_blender(blender, COMPILER, SOURCE, tuned_path, RECIPE, output)
    assert result.returncode == 0, result.stdout + result.stderr
    tuned = json.loads(output.with_suffix(".json").read_text())
    original = json.loads((ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-recipe-actions-v1.json").read_text())
    tuned_tail = tuned["clips"]["TailWag"]["max_rotation_degrees"]["tail_1"]
    original_tail = original["clips"]["TailWag"]["max_rotation_degrees"]["tail_1"]
    assert abs(tuned_tail * 2 - original_tail) < 0.01
    assert tuned["clips"]["TailWag"]["max_paw_drift_m"] == 0

    profile["ground_z_m"] = -0.3
    invalid_path = tmp_path / "bad-ground-profile.json"
    invalid_path.write_text(json.dumps(profile))
    rejected = run_blender(
        blender, COMPILER, SOURCE, invalid_path, RECIPE,
        tmp_path / "should-not-build.blend",
    )
    assert rejected.returncode != 0 or "Traceback" in rejected.stderr
    assert not (tmp_path / "should-not-build.blend").exists()
