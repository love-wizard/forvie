"""The first-hit audit must preserve the joint-to-visible-skin diagnosis."""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script/audit-pet-joint-surface.py"
spec = importlib.util.spec_from_file_location("pet_joint_surface", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_depth_sign_distinguishes_occluding_skin_from_missing_outer_skin():
    assert module.joint_surface_depth(2.0, 1.92) == 0.08
    assert module.joint_surface_depth(2.0, 2.258) == -0.258


def test_versioned_jump_candidate_exposes_hind_knee_surface_gap(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = ROOT / "art/forest01/candidates/locomotion-v1/jump-inplace-v11.blend"
    output = tmp_path / "joint-surface.json"
    result = subprocess.run([
        blender, "-b", "--python-exit-code", "1", "--python", str(SCRIPT), "--",
        str(source), str(output), "--frame", "16",
        "--armature", "WB_FS_TRELLIS_deformation_probe",
        "--mesh", "WB_FS_v1.0_continuous_mobile_probe",
        "--bone", "hind_l_upper", "--bone", "hind_r_upper",
    ], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.read_text())
    assert report["frame"] == 16
    assert len(report["joints"]) == 2
    assert all(row["first_mesh"] is not None for row in report["joints"])
    assert all("joint_to_visible_skin_m" in row for row in report["joints"])
    near_knee = next(row for row in report["joints"] if row["bone"] == "hind_r_upper")
    assert near_knee["joint_to_visible_skin_m"] < -0.05
    assert near_knee["visible_face_weights"]["hind_r_lower"] > 0.2
    assert near_knee["first_face"] == 14515
    assert len(near_knee["visible_face_vertex_ids"]) == 3
    assert abs(near_knee["visible_face_rest_center_world_m"][1]) < 0.03
    far_knee = next(row for row in report["joints"] if row["bone"] == "hind_l_upper")
    assert far_knee["visible_face_weights"]["hind_r_upper"] > 0.5
