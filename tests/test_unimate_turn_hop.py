"""Check the Forest Spirit turn retarget against the native 31-bone rig."""

import json
import ast
import re
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "art/forest01/candidates/unimate-probe-2026-11-30"
SCRIPT = PROBE / "retarget_turn_hop.py"
SOURCE = ROOT / "art/forest01/candidates/trellis2-forest-spirit-mobile-recipe-actions-v7-earfix-face.blend"
TURN = PROBE / "animated/forest_spirit_rigged_rest-turn-in-place-rep_0-0.glb"


def test_turn_hop_retargets_and_passes_contact_gates(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "turn-hop.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(SCRIPT), "--", str(SOURCE),
         str(TURN), str(output)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.exists()
    report = json.loads(output.with_name(output.stem + "-motion.json").read_text())
    assert report["bones"] == 31
    assert report["frames"] == 60
    assert 170 <= report["turn_degrees"] <= 190
    assert report["grounded_paw_drift_m"] <= 0.002
    assert report["lowest_mesh_z_m"] >= -0.52
    assert report["airborne_clearance_m"] >= 0.05
    assert report["status"] == "structural_pass_visual_review_required"


def test_candidate_usdz_uses_exact_shipped_joint_order():
    usdcat = shutil.which("usdcat")
    if not usdcat:
        pytest.skip("USD tools are unavailable")

    def joint_order(path):
        result = subprocess.run([usdcat, str(path)], capture_output=True,
                                text=True, check=True, timeout=30)
        match = re.search(r"uniform token\[\] joints = (\[[^\]]+\])", result.stdout)
        assert match, path
        return ast.literal_eval(match.group(1))

    shipped = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
    candidate = PROBE / "retarget-turn-hop-v4.usdz"
    assert len(joint_order(candidate)) == 31
    assert joint_order(candidate) == joint_order(shipped)
