"""Guard animation-only USDZ binding against the main pet's skeleton."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "script/audit-usdz-skeleton-compat.py"
MAIN_V10 = ROOT / "apps/ios/WildboundApp/Assets/ForestSpirit.usdz"
CANDIDATE = ROOT / "art/forest01/candidates/locomotion-v1/bind-migration-v1"
ORIGINAL_REEXPORTS = CANDIDATE / "original-reexports"
EAR_V4 = ROOT / "art/forest01/candidates/interaction-ear-v1/ear-touch-listen-v4.usdz"


@pytest.mark.parametrize(
    ("main", "action", "compatible", "changed_bind_count"),
    [
        (CANDIDATE / "forest-spirit-v13-main.usdz",
         CANDIDATE / "forest-spirit-v13-directional-jump-v6.usdz", True, 0),
        (MAIN_V10, CANDIDATE / "forest-spirit-v13-directional-jump-v6.usdz",
         False, 8),
        (MAIN_V10,
         ROOT / "art/forest01/candidates/locomotion-v1/walk-loop-v6-chestfix-preview.usdz",
         True, 0),
    ],
)
def test_usdz_bind_matrix_gate_distinguishes_rest_pose_from_rig_change(
        tmp_path, main, action, compatible, changed_bind_count):
    if not shutil.which("usdcat"):
        pytest.skip("OpenUSD usdcat is unavailable")
    output = tmp_path / "audit.json"
    result = subprocess.run(
        [sys.executable, str(AUDIT), str(main), str(action), str(output)],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.read_text())
    assert report["joint_count"] == 31
    assert report["same_joint_order"] is True
    assert report["binding_compatible"] is compatible
    assert len(report["changed_bind_joints"]) == changed_bind_count
    assert report["runtime_playback_verified"] is False


@pytest.mark.parametrize(
    ("shipped_name", "rebuilt", "difference_kind"),
    [
        ("ForestSpiritEarTouch.usdz", EAR_V4, "none"),
        ("ForestSpiritEarTouch.usdz",
         ORIGINAL_REEXPORTS / "ForestSpiritEarTouch.usdz", "timing"),
        ("ForestSpiritNod.usdz", ORIGINAL_REEXPORTS / "ForestSpiritNod.usdz", "numeric"),
        ("ForestSpiritNod.usdz", ORIGINAL_REEXPORTS / "ForestSpiritNod-library.usdz", "none"),
    ],
)
def test_usdz_animation_parity_ignores_proxy_prim_order_but_detects_wrong_source(
        tmp_path, shipped_name, rebuilt, difference_kind):
    if not shutil.which("usdcat"):
        pytest.skip("OpenUSD usdcat is unavailable")
    output = tmp_path / "parity.json"
    result = subprocess.run(
        [sys.executable, str(ROOT / "script/audit-usdz-animation-parity.py"),
         str(ROOT / "apps/ios/WildboundApp/Assets" / shipped_name),
         str(rebuilt), str(output)],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.read_text())
    assert report["joint_count"] == 31
    assert report["animation_identical"] is (difference_kind == "none")
    assert not report["missing_fields"]
    assert report["structural_differences"] == (
        ["rotations.timeSamples: sample keys differ"]
        if difference_kind == "timing" else []
    )
    if difference_kind in ("none", "timing"):
        assert report["max_numeric_delta"] == 0.0
    else:
        assert report["max_numeric_delta"] > 0.001


def test_v13_migration_manifest_covers_its_original_shipped_motions(tmp_path):
    if not shutil.which("usdcat"):
        pytest.skip("OpenUSD usdcat is unavailable")
    manifest = json.loads((CANDIDATE / "migration-manifest.json").read_text())
    pending = set(manifest.get("pending_current_sources", []))
    assert pending == {"apps/ios/WildboundApp/Assets/ForestSpiritEarTouch.usdz"}
    debug_only = {"ForestSpiritV13FullJumpProbe.usdz", "ForestSpiritContentLeanV1.usdz"}
    shipped = {
        str(path.relative_to(ROOT))
        for path in (ROOT / "apps/ios/WildboundApp/Assets").glob("ForestSpirit*.usdz")
        if path.name != "ForestSpirit.usdz"
        and "Preview" not in path.stem
        and path.name not in debug_only
    }
    archived = {row["shipped"] for row in manifest["clips"]}
    assert manifest["existing_clip_count"] == manifest["candidate_count"] == len(archived)
    assert archived <= shipped
    assert shipped - archived == {
        "apps/ios/WildboundApp/Assets/ForestSpiritLookAroundV1.usdz"
    }
    main = ROOT / manifest["v13_main"]
    for index, row in enumerate(manifest["clips"]):
        assert row["action_source_matches_shipped"] is (row["shipped"] not in pending)
        if row["shipped"] not in pending:
            assert row["max_frame_mesh_delta_m"] < 1e-5
        assert row["arkit_pass"] is True
        candidate = ROOT / row["candidate"]
        assert candidate.is_file() and candidate.stat().st_size > 1000
        output = subprocess.run(
            [sys.executable, str(ROOT / "script/audit-usdz-skeleton-compat.py"),
             str(main), str(candidate), str(tmp_path / f"bind-{index}.json")],
            capture_output=True, text=True, timeout=30,
        )
        assert output.returncode == 0, output.stdout + output.stderr
        report = json.loads((tmp_path / f"bind-{index}.json").read_text())
        assert report["binding_compatible"] is True, row["shipped"]


def test_v13_runtime_candidate_covers_current_actions_and_debug_previews(tmp_path):
    if not shutil.which("usdcat"):
        pytest.skip("OpenUSD usdcat is unavailable")
    base = ROOT / "art/forest01/candidates/locomotion-v1"
    v2 = base / "bind-migration-v2"
    v3 = base / "bind-migration-v3"
    manifest = json.loads((v3 / "migration-manifest-v3.json").read_text())
    previews = json.loads((v3 / "debug-preview-migration-v3.json").read_text())
    main = ROOT / manifest["v13_main"]
    assert manifest["pending_current_sources"] == []
    assert len(manifest["clips"]) == 19
    assert {row["preview"] for row in previews["previews"]} == {
        "SleepyPreview", "ListenDirectionPreview", "GreetBowPreview",
        "BodyTapAckPreview",
    }
    original = subprocess.check_output(
        ["usdcat", str(v2 / "forest-spirit-v13-split-face.usdz")], text=True,
    )
    repaired = subprocess.check_output(["usdcat", str(main)], text=True)
    assert original.replace("WB_FS_TRELLIS_deformation_probe_001",
                            "WB_FS_TRELLIS_deformation_probe") == repaired
    candidates = [ROOT / row["candidate"] for row in manifest["clips"]]
    candidates += [ROOT / row["candidate"] for row in previews["previews"]]
    assert len(candidates) == 23
    for index, action in enumerate(candidates):
        report_path = tmp_path / f"bind-{index}.json"
        subprocess.run(
            [sys.executable, str(ROOT / "script/audit-usdz-skeleton-compat.py"),
             str(main), str(action), str(report_path)],
            check=True, capture_output=True, text=True, timeout=30,
        )
        report = json.loads(report_path.read_text())
        assert report["binding_compatible"] is True, action
