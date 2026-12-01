"""Rebuild the shipped curious action from its editable source and rig shell."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/expression-curious-v1"
MAIN = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
SHIPPED = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritCuriousLook.usdz"


def test_curious_action_rebuilds_to_shipped_animation(tmp_path):
    blender = shutil.which("blender")
    if not blender or not shutil.which("usdcat") or not shutil.which("usdzip"):
        pytest.skip("Blender and USD command line tools are required")
    raw = tmp_path / "curious.usdc"
    packaged = tmp_path / "curious.usdz"
    exported = subprocess.run([
        blender, "--python-exit-code", "1", "-b", "--python",
        str(ROOT / "script/export-pet-action-only.py"), "--",
        str(CASE / "curious-look-v1.blend"), "WB_FS_v1.0_CuriousLook", str(raw),
    ], capture_output=True, text=True)
    assert exported.returncode == 0, exported.stdout + exported.stderr
    subprocess.run([
        sys.executable, str(ROOT / "script/repackage-pet-action-usdz.py"),
        str(raw), str(CASE / "curious-look-v0-shell.usdz"), str(packaged),
    ], check=True)
    checked = subprocess.run(["usdchecker", "--arkit", str(packaged)],
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    parity_path = tmp_path / "animation-parity.json"
    subprocess.run([
        sys.executable, str(ROOT / "script/audit-usdz-animation-parity.py"),
        str(SHIPPED), str(packaged), str(parity_path),
    ], check=True)
    assert json.loads(parity_path.read_text())["animation_identical"]
    bind_path = tmp_path / "bind.json"
    subprocess.run([
        sys.executable, str(ROOT / "script/audit-usdz-skeleton-compat.py"),
        str(MAIN), str(packaged), str(bind_path),
    ], check=True)
    assert json.loads(bind_path.read_text())["binding_compatible"]
