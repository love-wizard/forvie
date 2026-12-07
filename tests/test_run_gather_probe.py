"""Keep the rejected gathered run pose reproducible for the next rig rebuild."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/locomotion-v1"


def test_crossed_paws_do_not_promote_gathered_run(tmp_path):
    blender = shutil.which("blender")
    if blender is None:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "run-gather.blend"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(CASE / "build_run_gather_probe.py"), "--",
         str(CASE / "forest-spirit-v13-flex-four-rig.blend"),
         str(CASE / "run-gait-profile-v16.json"), str(output)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["frames"] == [1, 25]
    assert report["max_ankle_error_m"] < .002
    assert report["loop_seam_m"] == 0
    assert report["flight_apex_paw_offsets"][0]["hind_minus_front_paw_x_m"] > 0
    assert report["flight_apex_paw_offsets"][0]["shoulder_hip_span_x_m"] < .3
    assert report["status"] == "visual_rejected_gather_probe"
    assert output.stat().st_size > 100_000


def test_explicit_joint_aim_still_requires_visual_approval(tmp_path):
    blender = shutil.which("blender")
    if blender is None:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "joint-aim.blend"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(CASE / "build_run_joint_pose_probe.py"), "--",
         str(CASE / "run-bound-v16-paws.blend"), str(output)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["frames"] == [1, 25]
    assert report["status"] == "visual_rejected_joint_aim_probe"
    assert [item["frame"] for item in report["apex"]] == [1, 9, 21, 25]
    assert report["apex"][0]["joints"] == report["apex"][-1]["joints"]
    assert max(error for item in report["apex"]
               for error in item["ankle_errors_m"].values()) < .002


def test_reversing_front_elbow_aim_changes_joint_without_fixing_run(tmp_path):
    blender = shutil.which("blender")
    if blender is None:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "elbow-orientation.blend"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(CASE / "build_run_elbow_orientation_probe.py"), "--",
         str(CASE / "run-bound-v16-paws.blend"), str(output)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    old = json.loads((CASE / "run-joint-pose-v17.json").read_text())
    assert report["frames"] == [1, 25]
    assert report["status"] == "visual_rejected_elbow_orientation_only"
    assert report["apex"][0]["joints"] == report["apex"][-1]["joints"]
    for side in ("front_l", "front_r"):
        # The old pole aimed the elbow ahead of the shoulder. Reversing the
        # aim must actually move it backward while retaining ankle contact.
        assert report["apex"][0]["joints"][side][0] < (
            old["apex"][0]["joints"][side][0] - 0.1
        )
    assert max(error for item in report["apex"]
               for error in item["ankle_errors_m"].values()) < .002


def test_shoulder_field_and_fold_reduce_gather_damage(tmp_path):
    blender = shutil.which("blender")
    if blender is None:
        pytest.skip("Blender CLI is unavailable")

    shoulder = tmp_path / "shoulder.blend"
    folded = tmp_path / "folded.blend"
    source = Path("art/forest01/candidates/locomotion-v1/run-elbow-v18.blend")
    audit = CASE / "run-elbow-v18-deformation.json"
    for script, arguments in (
        ("repair_shoulder_weight_field_probe.py", [source, audit, shoulder]),
        ("build_run_fold_pose_probe.py", [shoulder, folded, "--front-outward"]),
    ):
        result = subprocess.run(
            [blender, "-b", "--python-exit-code", "1", "--python",
             str(CASE / script), "--", *map(str, arguments)],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    shoulder_report = json.loads(shoulder.with_suffix(".json").read_text())
    fold_report = json.loads(folded.with_suffix(".json").read_text())
    assert shoulder_report["bones"] == 31
    assert shoulder_report["triangles"] == 14_958
    assert all(region["region_vertices"] > 300
               for region in shoulder_report["changed_regions"].values())
    assert fold_report["front_outward_m"] == .07
    assert fold_report["poses"][0]["legs"] == fold_report["poses"][-1]["legs"]
    apex = fold_report["poses"][1]["legs"]
    assert apex["front_l"]["ankle_xyz"][1] - apex["front_r"]["ankle_xyz"][1] > .25
    assert max(leg["ankle_error_m"] for pose in fold_report["poses"]
               for leg in pose["legs"].values()) < .002
    assert fold_report["max_ankle_error_m"] < .002
    assert fold_report["lowest_mesh_z_m"] >= -.505

    output_audit = tmp_path / "fold-audit.json"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(ROOT / "script/audit-pet-deformation.py"), "--",
         str(folded), str(output_audit), "1", "9"],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    before = json.loads(audit.read_text())
    after = json.loads(output_audit.read_text())
    assert after["stretch_over_2"] < before["stretch_over_2"] / 2
    assert after["max_stretch_ratio"] < before["max_stretch_ratio"]
