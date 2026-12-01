"""Rebuild and review the Forest Spirit's editable back-pat candidate."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/interaction-back-v1"
MAIN = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
APP_ACTION = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritBackPatV3.usdz"
SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"


def run_blender(script, *args):
    return subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
        str(ROOT / script), "--", *map(str, args),
    ], capture_output=True, text=True)


def test_back_pat_rebuild_matches_app_clip_and_main_bind(tmp_path):
    if not shutil.which("blender") or not shutil.which("usdcat") or not shutil.which("usdzip"):
        pytest.skip("Blender and USD command line tools are required")
    blend = tmp_path / "back-pat.blend"
    build = run_blender("script/compile-pet-motions.py", SOURCE,
                        CASE / "back-pat-profile-v2.json",
                        CASE / "back-pat-recipe-v3.json", blend)
    assert build.returncode == 0, build.stdout + build.stderr
    report = json.loads(blend.with_suffix(".json").read_text())
    clip = report["clips"]["BackPatV3"]
    assert report["bones"] == 31 and report["triangles"] == 14958
    assert clip["frames"] == [1, 68]
    assert clip["max_paw_drift_m"] <= 0.002
    assert clip["loop_error_degrees"] <= 0.05
    assert clip["max_rotation_degrees"]["head"] >= 17
    raw, packaged = tmp_path / "back-pat.usdc", tmp_path / "back-pat.usdz"
    exported = run_blender("script/export-pet-action-only.py", blend,
                           "WB_FS_v1.0_BackPatV3", raw)
    assert exported.returncode == 0, exported.stdout + exported.stderr
    subprocess.run([
        sys.executable, str(ROOT / "script/repackage-pet-action-usdz.py"),
        str(raw), str(ROOT / "art/forest01/candidates/expression-curious-v1/curious-look-v0-shell.usdz"),
        str(packaged),
    ], check=True)
    checked = subprocess.run(["usdchecker", "--arkit", str(packaged)],
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    parity = tmp_path / "parity.json"
    subprocess.run([sys.executable, str(ROOT / "script/audit-usdz-animation-parity.py"),
                    str(APP_ACTION), str(packaged), str(parity)], check=True)
    assert json.loads(parity.read_text())["animation_identical"]
    bind = tmp_path / "bind.json"
    subprocess.run([sys.executable, str(ROOT / "script/audit-usdz-skeleton-compat.py"),
                    str(MAIN), str(packaged), str(bind)], check=True)
    assert json.loads(bind.read_text())["binding_compatible"]


def test_back_pat_fullspeed_renderer_covers_every_frame(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    frames = tmp_path / "frames"
    rendered = run_blender("script/render-pet-action-fullspeed.py",
                           CASE / "back-pat-v3.blend", CASE / "back-pat-profile-v2.json",
                           "WB_FS_v1.0_BackPatV3", frames, "threequarter", 128)
    assert rendered.returncode == 0, rendered.stdout + rendered.stderr
    manifest = json.loads((frames / "manifest.json").read_text())
    assert manifest["frames"] == [1, 68]
    assert len(manifest["images"]) == 68
    assert all((frames / name).stat().st_size > 1000 for name in manifest["images"])
