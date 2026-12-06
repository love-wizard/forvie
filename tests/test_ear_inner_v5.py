"""Keep the ear UV review reproducible without changing the shipped pet."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/ear-inner-topology-review-v5"
SOURCE = ROOT / "art/forest01/candidates/ear-inner-topology-review-v4/ear-inner-v4.blend"


def test_ear_inner_v5_rebuilds_from_v4_without_mutating_it(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender is required for the editable ear asset")
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    output = tmp_path / "ear.blend"
    subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(CASE / "build_ear_inner_v5.py"), "--", str(SOURCE),
         str(output), str(tmp_path / "review"), "--no-render"],
        check=True, capture_output=True, text=True,
    )
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["source_sha256"] == source_hash
    assert report["affected_faces"] == [233, 235, 237, 238, 7226, 7253, 7268]
    assert report["peach_uv"] == [0.525, 0.344]
    assert report["candidate_triangles"] == 14899
    assert report["bones"] == 31
    assert report["normal_transfer_group"] == "OriginalBodyOnlyNormals"
    assert report["leaf_faces_reversed"] == 96
    assert report["leaf_front_faces_after"] >= 80
    assert report["shape_keys_preserved"] is True
    assert report["status"] == "offline_visual_candidate_phone_unverified"
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash


def test_ear_inner_v5_is_the_debug_preview():
    preview = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritGreetBowMainPreview.usdz"
    assert preview.read_bytes() == (CASE / "ear-inner-v5.usdz").read_bytes()


def test_side_ear_root_is_inherited_geometry(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender is required for the ear source audit")
    source = CASE / "ear-inner-v5.blend"
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    prefix = tmp_path / "side-source"
    subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(CASE / "audit_side_ear_v5.py"), "--", str(source), str(prefix),
         "--no-render"],
        check=True, capture_output=True, text=True,
    )
    report = json.loads(prefix.with_suffix(".json").read_text())
    assert report["source_sha256"] == source_hash
    assert report["original_body_face_count"] == 14567
    assert report["appended_leaf_faces"] == 96
    assert [sample["face"] for sample in report["side_ear_root_samples"]] == [
        573, 8424, 8376, 8422,
    ]
    assert all(sample["source"] == "inherited_body" for sample in report["side_ear_root_samples"])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
