"""Check that the rig audit separates a textured mesh from a skinned pet."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "art/forest01/candidates"


@pytest.mark.parametrize(
    ("filename", "expected_triangles", "expected_bones", "expected_bound"),
    [
        ("trellis2-forest-spirit-mobile-autorig-input-v1.glb", 14_958, 0, 0),
        ("trellis2-forest-spirit-hero-idle-v3.glb", 72_408, 31, 85_105),
    ],
)
def test_audit_reports_skin_and_texture_without_claiming_visual_quality(
    tmp_path, filename, expected_triangles, expected_bones, expected_bound
):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    report_path = tmp_path / "rig-audit.json"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "audit_rigged_glb.py"),
         "--", str(CANDIDATES / filename), str(report_path)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(report_path.read_text())
    assert report["triangles"] == expected_triangles
    assert report["bone_count"] == expected_bones
    assert report["coverage"].get("bound", 0) == expected_bound
    assert report["images"] and report["images"][0]["width"] == 2048
    assert report["status"] == "structural_audit_only_visual_deformation_not_verified"
