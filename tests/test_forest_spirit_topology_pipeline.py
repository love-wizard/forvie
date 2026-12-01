"""Check the reproducible topology and experimental rig pipeline."""

import json
import shutil
import struct
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "art/forest01/candidates"


def run_blender(script, *args):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / script), "--", *map(str, args)],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_source_face_has_painted_eye_that_needs_rebuilding():
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    result = subprocess.run(
        [blender, "-b", str(CANDIDATES / "forest-spirit-idle-candidate-v3.blend"),
         "--python", str(CANDIDATES / "probe_eye_surface.py")],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    marker = next(line for line in result.stdout.splitlines() if line.startswith("DARK_EYE_TEXELS "))
    assert int(marker.split()[1]) > 0


def test_face_rebuild_probe_keeps_visual_rejection_explicit(tmp_path):
    target = tmp_path / "face-probe.blend"
    run_blender(
        "rebuild_face_candidate.py",
        CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend",
        target,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert len(report["eye_objects"]) == 10
    assert report["lid_shape_keys"] == 4
    assert report["paint_cover_vertices"] > 0
    assert report["status"] == "visual_probe_only"


def test_topology_candidate_and_rig_are_reproducible(tmp_path):
    source = CANDIDATES / "hunyuan-design-bible-textured-full-v1.glb"
    body = tmp_path / "body.blend"
    glb = tmp_path / "body.glb"
    run_blender("build_topology_candidate.py", source, body, glb)
    topology = json.loads(body.with_suffix(".json").read_text())
    assert topology["components_after_cleanup"] == 1
    assert 8_000 <= topology["triangles_after_decimate"] <= 15_000
    assert topology["uv_layers"] >= 1
    assert topology["materials"] >= 1
    assert body.stat().st_size > 0 and glb.stat().st_size > 0

    rigged = tmp_path / "rigged.blend"
    run_blender("rig_topology_candidate.py", body, rigged)
    rig = json.loads(rigged.with_suffix(".json").read_text())
    assert 25 <= rig["bones"] <= 35
    assert rig["weighted_vertices"] == rig["vertices"]
    assert rig["vertex_groups"] == rig["deform_bones"]
    assert min(rig["strongly_weighted_vertices_by_bone"].values()) >= 20
    assert rigged.stat().st_size > 0

    refined = tmp_path / "refined.blend"
    run_blender("refine_rig_weights.py", rigged, refined)
    cleanup = json.loads(refined.with_suffix(".json").read_text())
    assert cleanup["adjusted_vertices"] > 0
    assert cleanup["weight_transferred"] > 0
    assert cleanup["vertices_pruned_to_four"] > 0
    assert cleanup["max_influences_after"] <= 4

    idle = tmp_path / "idle.blend"
    run_blender("build_idle_candidate.py", refined, idle)
    animation = json.loads(idle.with_suffix(".json").read_text())
    assert animation["frames"] == [1, 97]
    assert "Breathe" in animation["shape_keys"]
    assert len(animation["actions"]) == 2

    exported = tmp_path / "idle.glb"
    run_blender("export_idle_candidate.py", idle, exported)
    with exported.open("rb") as stream:
        assert stream.read(4) == b"glTF"
        stream.read(8)
        length, kind = struct.unpack("<II", stream.read(8))
        assert kind == 0x4E4F534A  # JSON chunk
        gltf = json.loads(stream.read(length))
    primitive = gltf["meshes"][0]["primitives"][0]
    assert gltf["accessors"][primitive["indices"]]["count"] // 3 == 14_000
    assert len(gltf["skins"][0]["joints"]) == 31
    assert len(primitive["targets"]) == 1
    assert "JOINTS_1" not in primitive["attributes"]
    assert {animation["name"] for animation in gltf["animations"]} == {
        "WB_FS_v1.0_Idle_Breathe_4s", "WB_FS_v1.0_BreatheMorph_4s"
    }
