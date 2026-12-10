"""Rebuild and check the first pet's visible look-around action."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/ambient-look-around-v1"
SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
PROFILE = ROOT / "art/forest01/candidates/interaction-back-v1/back-pat-profile-v2.json"
ASSETS = ROOT / "apps/ios/WildboundApp/Assets"


def run_blender(script, *args):
    return subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b", "--python",
        str(ROOT / script), "--", *map(str, args),
    ], capture_output=True, text=True)


def test_look_around_rebuild_matches_shipped_action(tmp_path):
    if not all(shutil.which(tool) for tool in ("blender", "usdcat", "usdzip", "usdchecker")):
        pytest.skip("Blender and OpenUSD command line tools are required")
    blend = tmp_path / "look-around.blend"
    result = run_blender("script/compile-pet-motions.py", SOURCE, PROFILE,
                         CASE / "look-around-recipe-v2.json", blend)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(blend.with_suffix(".json").read_text())
    clip = report["clips"]["HeadShake"]
    assert report["bones"] == 31 and report["triangles"] == 14958
    assert clip["frames"] == [1, 91]
    assert clip["max_paw_drift_m"] <= 0.002
    assert clip["loop_error_degrees"] <= 0.05
    assert clip["max_rotation_degrees"]["head"] >= 33
    assert clip["max_rotation_degrees"]["neck"] >= 14

    raw, packaged = tmp_path / "look-around.usdc", tmp_path / "look-around.usdz"
    result = run_blender("script/export-pet-action-only.py", blend,
                         "WB_FS_v1.0_HeadShake", raw)
    assert result.returncode == 0, result.stdout + result.stderr
    subprocess.run([
        sys.executable, str(ROOT / "script/repackage-pet-action-usdz.py"),
        str(raw), str(CASE / "headshake-shipped-before-v2.usdz"), str(packaged),
    ], check=True)
    checked = subprocess.run(["usdchecker", "--arkit", str(packaged)],
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    parity = tmp_path / "parity.json"
    subprocess.run([sys.executable, str(ROOT / "script/audit-usdz-animation-parity.py"),
                    str(ASSETS / "ForestSpiritHeadShake.usdz"), str(packaged),
                    str(parity)], check=True)
    assert json.loads(parity.read_text())["animation_identical"]
    bind = tmp_path / "bind.json"
    subprocess.run([sys.executable, str(ROOT / "script/audit-usdz-skeleton-compat.py"),
                    str(ASSETS / "ForestSpirit.usdz"), str(packaged), str(bind)],
                   check=True)
    assert json.loads(bind.read_text())["binding_compatible"]


def test_look_around_fullspeed_review_has_every_frame():
    manifest = json.loads((CASE / "fullspeed-v2/manifest.json").read_text())
    assert manifest["action"] == "WB_FS_v1.0_HeadShake"
    assert manifest["fps"] == 30 and manifest["frames"] == [1, 91]
    assert len(manifest["images"]) == 91
    assert all((CASE / "fullspeed-v2" / name).stat().st_size > 1000
               for name in manifest["images"])


def test_look_around_v13_port_covers_shipped_frames():
    migration = ROOT / "art/forest01/candidates/locomotion-v1/bind-migration-v1"
    manifest = json.loads((migration / "migration-manifest.json").read_text())
    row = next(item for item in manifest["clips"]
               if item["shipped"].endswith("ForestSpiritHeadShake.usdz"))
    report = json.loads((migration / "ported-base/HeadShake-v2.json").read_text())
    assert row["frame_range"] == [1, 91]
    assert row["action_source_matches_shipped"]
    assert row["binding_compatible_with_v13_main"] and row["arkit_pass"]
    assert report["clips"]["HeadShake"]["frame_range"] == [1, 91]
    assert report["clips"]["HeadShake"]["max_evaluated_vertex_delta_m"] < 1e-5
    assert row["max_frame_mesh_delta_m"] == report["clips"]["HeadShake"][
        "max_evaluated_vertex_delta_m"]


def test_new_look_around_rebuild_matches_bundled_clip(tmp_path):
    if not all(shutil.which(tool) for tool in ("blender", "usdcat", "usdzip", "usdchecker")):
        pytest.skip("Blender and OpenUSD command line tools are required")
    case = ROOT / "art/forest01/candidates/idle-look-around-v1"
    source = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
    profile = ROOT / "art/forest01/motion-profile-v1.json"
    recipe = case / "look-around-recipe-v1.json"
    blend = tmp_path / "look-around.blend"
    compiled = run_blender("script/compile-pet-motions.py", source, profile, recipe, blend)
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    report = json.loads(blend.with_suffix(".json").read_text())
    clip = report["clips"]["LookAroundV1"]
    assert report["bones"] == 31 and report["triangles"] == 14958
    assert clip["frames"] == [1, 121]
    assert clip["max_paw_drift_m"] <= 0.002
    assert clip["loop_error_degrees"] <= 0.05
    assert clip["max_rotation_degrees"]["head"] >= 15

    raw, packaged = tmp_path / "look-around.usdc", tmp_path / "look-around.usdz"
    exported = run_blender("script/export-pet-action-only.py", blend,
                           "WB_FS_v1.0_LookAroundV1", raw)
    assert exported.returncode == 0, exported.stdout + exported.stderr
    subprocess.run([
        sys.executable, str(ROOT / "script/repackage-pet-action-usdz.py"),
        str(raw), str(ASSETS / "ForestSpiritBodyTapAck.usdz"), str(packaged),
    ], check=True)
    checked = subprocess.run(["usdchecker", "--arkit", str(packaged)],
                             capture_output=True, text=True)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    parity = tmp_path / "look-around-parity.json"
    subprocess.run([
        sys.executable, str(ROOT / "script/audit-usdz-animation-parity.py"),
        str(ASSETS / "ForestSpiritLookAroundV1.usdz"), str(packaged), str(parity),
    ], check=True)
    assert json.loads(parity.read_text())["animation_identical"]
    bind = tmp_path / "look-around-bind.json"
    subprocess.run([
        sys.executable, str(ROOT / "script/audit-usdz-skeleton-compat.py"),
        str(ASSETS / "ForestSpirit.usdz"), str(packaged), str(bind),
    ], check=True)
    assert json.loads(bind.read_text())["binding_compatible"]
