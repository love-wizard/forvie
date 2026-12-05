"""The ear-inner art probe stays reproducible and isolated from the App."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/ear-inner-topology-review-v4"
SOURCE = ROOT / "art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v22-ear.blend"


def test_ear_inner_v4_rebuild_preserves_source_and_limits_normal_transfer(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender is required for the editable ear asset")
    before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    output = tmp_path / "ear.blend"
    subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(CASE / "build_ear_inner_v4.py"), "--", str(SOURCE), str(output),
         str(tmp_path / "review"), "--no-render"],
        check=True, capture_output=True, text=True,
    )
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["reprojected_uv_faces"] == 64
    assert report["leaf_triangles"] == 96
    assert report["candidate_triangles"] == 14899
    assert report["skinned_leaf_vertices"] == 81
    assert report["normal_transfer_original_vertices"] == 7234
    assert report["normal_transfer_group"] == "OriginalBodyOnlyNormals"
    assert report["status"] == "offline_visual_candidate_phone_unverified"
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == before


def test_ear_inner_v4_is_not_the_app_preview():
    preview = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritGreetBowMainPreview.usdz"
    v22 = ROOT / "art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v22-main.usdz"
    assert preview.read_bytes() == v22.read_bytes()


def test_ear_residual_audit_identifies_unrepaired_uv_islands(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender is required for the ear render ray audit")
    report_path = tmp_path / "residual.json"
    subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(CASE / "audit_residual_ear.py"), "--",
         str(CASE / "ear-inner-v4.blend"), str(CASE / "review/front.png"),
         str(report_path)],
        check=True, capture_output=True, text=True,
    )
    report = json.loads(report_path.read_text())
    faces = {face["face"]: face for face in report["faces"]}
    assert report["bright_body_samples"] > 0
    assert {233, 7253}.issubset(faces)
    assert faces[233]["uv_center"][0] > 0.8
    assert faces[7253]["uv_center"][1] > 0.7
