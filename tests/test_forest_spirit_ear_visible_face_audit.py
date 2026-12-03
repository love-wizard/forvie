"""Keep the rejected ear repaint probe reproducible without touching production art."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "art/forest01/candidates/ear-inner-topology-review-v3"
CANDIDATE = ROOT / "art/forest01/candidates/ear-inner-topology-review-v2/parametric-leaf-v1.blend"
IMAGE = ROOT / "art/forest01/candidates/ear-inner-topology-review-v2/review-front.png"


def run_blender(script, *args):
    result = subprocess.run(
        [shutil.which("blender"), "-b", "--python", str(REVIEW / script), "--", *map(str, args)],
        cwd=ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_visible_face_audit_and_rejected_repaint_are_isolated(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender is unavailable")

    source_hash = hashlib.sha256(CANDIDATE.read_bytes()).hexdigest()
    faces = tmp_path / "faces.json"
    visible = tmp_path / "visible.json"
    repaint = tmp_path / "repaint.png"
    run_blender("audit_ear_faces.py", CANDIDATE, faces)
    run_blender("sample_visible_ear.py", CANDIDATE, IMAGE, visible)
    run_blender("probe_repaint_old_leaves.py", CANDIDATE, visible, repaint, "--no-render")

    assert json.loads(faces.read_text())["face_count"] == 518
    assert len(json.loads(visible.read_text())["rows"]) == 1149
    report = json.loads(repaint.with_suffix(".json").read_text())
    assert report["selected_count"] == 40
    assert report["status"] == "diagnostic_uv_repaint_only"
    assert hashlib.sha256(CANDIDATE.read_bytes()).hexdigest() == source_hash
    assert not list(tmp_path.glob("repaint-*.png"))
