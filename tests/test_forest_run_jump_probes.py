"""Check grounded endpoints and airborne separation in internal motion probes."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "art/forest01/candidates/run-jump-v1"
MOTHER = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"


@pytest.mark.parametrize("kind,peak_clearance", [("run", 0.12), ("jump", 0.3)])
def test_internal_bound_has_distinct_flight_and_closed_endpoints(tmp_path, kind, peak_clearance):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / f"{kind}.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(PROBE / "build_bound_actions.py"),
         "--", str(MOTHER), str(output), kind],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert output.stat().st_size > 1000
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["kind"] == kind
    assert report["max_ankle_error_m"] < 0.002
    assert report["ankle_seam_m"] < 0.001
    assert report["mesh_seam_m"] < 0.002
    assert report["peak_mesh_clearance_m"] > peak_clearance
    assert report["min_mesh_z_m"] >= -0.515
