"""Check the four-view mesh and provisional color projection artifacts."""

import json
import shutil
import struct
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "art/forest01/candidates"


def test_multiview_mesh_is_saved_and_unrigged():
    report = json.loads((CANDIDATES / "hunyuan-multiview-forest-spirit-shape-v1-audit.json").read_text())
    assert report["mesh_objects"] == 1
    assert report["components"] == 1
    assert report["bones"] == 0
    assert report["shape_keys"] == 0
    assert report["materials"] == 0
    assert report["triangles"] > 15_000


def test_reference_projection_exports_vertex_color_without_claiming_acceptance(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = CANDIDATES / "forest-spirit-multiview-topology-v1.blend"
    target = tmp_path / "projection.blend"
    exported = tmp_path / "projection.glb"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "project_multiview_color.py"),
         "--", str(source), str(target), str(exported)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["triangles"] == 14_000
    assert report["color_attribute"] == "WB_reference_color"
    assert sum(report["primary_view_vertices"].values()) == report["vertices"]
    assert report["status"] == "visual_probe_only"
    with exported.open("rb") as stream:
        assert stream.read(4) == b"glTF"
        stream.read(8)
        length, kind = struct.unpack("<II", stream.read(8))
        assert kind == 0x4E4F534A
        gltf = json.loads(stream.read(length))
    assert "COLOR_0" in gltf["meshes"][0]["primitives"][0]["attributes"]
