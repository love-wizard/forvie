"""Verify the approved Tide 02 reference and review artifacts remain inspectable."""

import hashlib
import importlib.util
import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
TIDE = ROOT / "art/tide02"
REFERENCE_SHA256 = "155b48011a3938b4687ab77b99c1ab5d2d74974004cdb152a9a9dc77a98ee63a"
STYLE_REFERENCE_SHA256 = "185e5ed2eabe41a61e698150b8e7f2fcb6bca029955b47722920b6cfb9e48bf3"
STYLE_INPUT_SHA256 = "29bfbd187ae6967f199dbadb98b03a956d470678a0041ae5ae2c6adc364cd0ec"


def test_approved_reference_is_unchanged():
    path = TIDE / "references/tide-spirit-turnaround-concept-v1.png"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == REFERENCE_SHA256
    with Image.open(path) as image:
        assert image.size == (2172, 724)


def test_generation_input_keeps_transparency_and_full_character():
    path = TIDE / "generation-inputs/tide-spirit-three-quarter-rgba-1024-v1.png"
    with Image.open(path) as image:
        assert image.mode == "RGBA"
        assert image.size == (1024, 682)
        assert image.getpixel((0, 0))[3] == 0
        assert image.getpixel((512, 341))[3] > 0


def test_approved_style_reference_and_transparent_input_are_preserved():
    reference = TIDE / "references/tide-spirit-style-aligned-three-quarter-v2-candidate.png"
    source = TIDE / "generation-inputs/tide-spirit-style-aligned-three-quarter-rgba-1024-v2.png"
    assert hashlib.sha256(reference.read_bytes()).hexdigest() == STYLE_REFERENCE_SHA256
    assert hashlib.sha256(source.read_bytes()).hexdigest() == STYLE_INPUT_SHA256
    with Image.open(reference) as image:
        assert image.size == (1536, 1024)
    with Image.open(source) as image:
        assert image.mode == "RGBA"
        assert image.size == (1024, 683)
        assert image.getpixel((0, 0))[3] == 0
        assert image.getchannel("A").getbbox() == (42, 19, 1004, 683)


def test_blockout_is_reviewable_but_cannot_be_promoted():
    output = TIDE / "blockout-v1"
    report = json.loads((output / "tide02-blockout-glb-audit-v1.json").read_text())
    assert report["mesh_components"] > 1
    assert report["bones"] == []
    assert report["shape_keys"] == []
    assert report["actions"] == []
    assert report["ready_for_expression_and_groom_review"] is False
    assert (output / "tide02-blockout-v1.blend").stat().st_size > 100_000
    assert (output / "tide02-blockout-v1.glb").read_bytes()[:4] == b"glTF"
    for view in ("front", "left", "back", "three-quarter"):
        with Image.open(output / f"tide02-blockout-{view}.png") as image:
            assert image.size == (800, 800)


def test_continuous_probe_is_one_source_mesh_but_still_unrigged():
    output = TIDE / "continuous-probe-v1"
    report = json.loads((output / "tide02-continuous-probe-v1.json").read_text())
    assert report["source_connected_components"] == 1
    assert 8_000 <= report["triangles"] <= 15_000
    assert report["uv_layers"] >= 1
    assert report["bones"] == 0
    assert report["shape_keys"] == 0
    assert report["actions"] == 0
    assert (output / "tide02-continuous-probe-v1.blend").stat().st_size > 100_000
    for view in ("front", "left", "back", "three-quarter"):
        with Image.open(output / f"tide02-continuous-{view}.png") as image:
            assert image.size == (800, 800)


def test_trellis_file_url_and_download_validation(tmp_path):
    script = ROOT / "script/generate-tide-spirit-trellis2.py"
    spec = importlib.util.spec_from_file_location("tide_trellis", script)
    pipeline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pipeline)

    assert pipeline.file_url({"path": "/tmp/gradio/model.glb"}) == (
        "https://microsoft-trellis-2.hf.space/gradio_api/file=/tmp/gradio/model.glb"
    )
    assert pipeline.file_url({"url": "https://example.test/model.glb"}) == (
        "https://example.test/model.glb"
    )
    path = tmp_path / "candidate.glb"
    path.write_bytes(b"glTF" + b"\x02\x00\x00\x00" + (20).to_bytes(4, "little") + b"12345678")
    assert pipeline.complete_glb(path)
    path.write_bytes(path.read_bytes() + b"x")
    assert not pipeline.complete_glb(path)


def test_trellis_source_is_complete_and_low_poly_probe_is_rejected():
    candidates = TIDE / "candidates"
    source = candidates / "trellis2-tide-spirit-v1.glb"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == (
        "16ca0cbc13817f4f30e1f74336714a88ac7b8833743d4e351624ffcd4cc773dd"
    )
    original = json.loads((candidates / "trellis2-tide-spirit-v1-audit.json").read_text())
    welded = json.loads((candidates / "trellis2-tide-spirit-v1-welded-audit.json").read_text())
    packed = json.loads((candidates / "trellis2-tide-spirit-source-v1.json").read_text())
    low = json.loads((candidates / "trellis2-tide-spirit-continuous-lod-v1.json").read_text())
    assert original["triangles"] > 250_000
    assert original["bones"] == original["shape_keys"] == original["actions"] == []
    assert welded["largest_components"][0] / welded["vertices_after_weld"] > 0.98
    assert packed["status"] == "authoring_source_unrigged"
    assert len(packed["packed_images"]) >= 2
    assert low["triangles"] == 15_000
    assert low["bones"] == 0
    assert low["status"] == "visual_probe_only"
    assert (candidates / "trellis2-tide-spirit-source-v1.blend").stat().st_size > 1_000_000
    for view in ("front", "left", "back", "right", "three-quarter"):
        with Image.open(candidates / f"trellis2-tide-spirit-v1-{view}.png") as image:
            assert image.size == (900, 900)


def test_style_aligned_trellis_source_and_review_views_are_preserved():
    candidates = TIDE / "candidates"
    prefix = "trellis2-tide-spirit-style-aligned-v2"
    model = candidates / f"{prefix}.glb"
    assert hashlib.sha256(model.read_bytes()).hexdigest() == (
        "f7bb4f0094026ab898ee07ca464e61777fb24f65a9229e525b62a3302f15588b"
    )
    generated = json.loads((candidates / f"{prefix}.json").read_text())
    audit = json.loads((candidates / f"{prefix}-audit.json").read_text())
    welded = json.loads((candidates / f"{prefix}-welded-audit.json").read_text())
    source = json.loads((candidates / f"{prefix}-source.json").read_text())
    assert generated["input"].endswith("style-aligned-three-quarter-rgba-1024-v2.png")
    assert generated["seed"] == 42
    assert generated["decimation_target"] == 300_000
    assert audit["triangles"] > 250_000
    assert audit["bones"] == audit["shape_keys"] == audit["actions"] == []
    assert welded["largest_components"][0] / welded["vertices_after_weld"] > 0.95
    assert source["status"] == "authoring_source_unrigged"
    assert len(source["packed_images"]) >= 3
    assert (candidates / f"{prefix}-source.blend").stat().st_size > 1_000_000
    for view in ("front", "left", "back", "right", "three-quarter"):
        with Image.open(candidates / f"{prefix}-{view}.png") as image:
            assert image.size == (900, 900)
    rejected = json.loads((candidates / f"{prefix}-identifier-review.json").read_text())
    assert rejected["status"] == "visual_probe_only_rejected"
    assert rejected["source"] == generated["output"]


def test_style_aligned_mobile_mesh_probes_are_not_promoted():
    candidates = TIDE / "candidates"
    for suffix in ("continuous-lod", "direct-lod-30k"):
        prefix = f"trellis2-tide-spirit-style-aligned-v2-{suffix}"
        report = json.loads((candidates / f"{prefix}.json").read_text())
        assert report["status"] == "visual_probe_only_rejected"
        assert report["bones"] == 0
        assert report["rejection_reason"]
        assert (candidates / f"{prefix}.blend").stat().st_size > 1_000_000
        for view in ("front", "left", "back", "right", "three-quarter"):
            with Image.open(candidates / f"{prefix}-{view}.png") as image:
                assert image.size == (900, 900)


