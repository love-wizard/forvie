"""Keep the Pixal3D candidate audit reproducible in Blender."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "art/forest01/candidates/pixal3d-design-bible-v1.glb"
AUDITOR = ROOT / "art/forest01/candidates/audit_glb.py"


def test_candidate_audit_matches_blender_output(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "audit.json"
    subprocess.run(
        [blender, "-b", "--python", str(AUDITOR), "--", str(CANDIDATE), str(output)],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    audit = json.loads(output.read_text())
    assert 8_000 <= audit["triangles"] <= 15_000
    assert audit["components"] > 1  # Candidate still needs retopology.
    assert audit["bones"] == audit["shape_keys"] == audit["actions"] == 0
