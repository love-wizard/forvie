"""Keep the rejected gathered run pose reproducible for the next rig rebuild."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/locomotion-v1"


def test_crossed_paws_do_not_promote_gathered_run(tmp_path):
    blender = shutil.which("blender")
    if blender is None:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "run-gather.blend"
    result = subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python",
         str(CASE / "build_run_gather_probe.py"), "--",
         str(CASE / "forest-spirit-v13-flex-four-rig.blend"),
         str(CASE / "run-gait-profile-v16.json"), str(output)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["frames"] == [1, 25]
    assert report["max_ankle_error_m"] < .002
    assert report["loop_seam_m"] == 0
    assert report["flight_apex_paw_offsets"][0]["hind_minus_front_paw_x_m"] > 0
    assert report["flight_apex_paw_offsets"][0]["shoulder_hip_span_x_m"] < .3
    assert report["status"] == "visual_rejected_gather_probe"
    assert output.stat().st_size > 100_000
