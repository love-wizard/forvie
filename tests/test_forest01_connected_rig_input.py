"""The rigging reference must stay welded after GLB export."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_connected_rig_input_survives_gltf_export(tmp_path: Path) -> None:
    blender = shutil.which("blender")
    if blender is None:
        pytest.skip("Blender is unavailable")
    output = tmp_path / "connected.glb"
    subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/build-forest01-connected-rig-input.py"), "--", str(output)],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    report = tmp_path / "audit.json"
    subprocess.run(
        [blender, "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/audit-forest01-asset.py"), "--", str(output), str(report)],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    data = json.loads(report.read_text())
    assert data["triangles"] == 14958
    assert data["vertices"] == 7323
    assert data["mesh_components"] == 1
    assert data["largest_component_fraction"] == 1.0
    assert data["bones"] == []
