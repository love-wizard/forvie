"""Check the extracted mouth material layer against the approved neutral face."""

import json
import shutil
import subprocess
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "art/forest01/candidates/expression-mouth-v1"
SOURCE = ROOT / "art/forest01/candidates/expression-eye-v1/face-atlas-v4-v10-skin.blend"
VISIBLE = CASE / "mouth-visible-grid-report-v1.json"


def blender(script, *args):
    result = subprocess.run([
        shutil.which("blender"), "--python-exit-code", "1", "-b",
        "--python", str(CASE / script), "--", *map(str, args),
    ], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def test_extracted_mouth_panel_preserves_neutral_face_and_budget(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    candidate = tmp_path / "mouth-panel.blend"
    blender("build_mouth_surface_panel.py", SOURCE, VISIBLE, candidate, "--extract")
    audit = json.loads(candidate.with_suffix(".json").read_text())
    assert audit["extracted"]
    assert audit["panel_faces"] == audit["panel_triangles"] == 31
    assert audit["total_triangles"] == 14958
    assert audit["bones"] == 31
    assert audit["status"] == "neutral_visual_candidate_only"
    deformation_report = tmp_path / "deformation.json"
    blender("compare_mouth_panel_deformation.py", SOURCE, candidate, deformation_report)
    deformation = json.loads(deformation_report.read_text())
    assert deformation["matched_triangles"] == 14958
    assert deformation["max_world_position_error_m"] < .0001
    assert deformation["status"] == "deformation_parity_pass"

    source_frames, candidate_frames = tmp_path / "source", tmp_path / "candidate"
    blender("render_mouth_open.py", SOURCE, source_frames, "--neutral-only")
    blender("render_mouth_open.py", candidate, candidate_frames, "--neutral-only")
    for view in ("front", "side"):
        before = rgb(source_frames / f"mouth-{view}-neutral.png")
        after = rgb(candidate_frames / f"mouth-{view}-neutral.png")
        assert np.abs(before - after).mean() < .01


def test_connected_face_preserves_neutral_and_idle_deformation(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    source = CASE / "mouth-panel-neutral-v2-extract.blend"
    connected = tmp_path / "connected.blend"
    blender("build_connected_face_base.py", source, connected)
    audit = json.loads(connected.with_suffix(".json").read_text())
    assert audit["welded_vertices"] == 7323
    assert audit["triangles"] == 14958
    assert audit["boundary_edges"] == audit["nonmanifold_edges"] == 0
    deformation_report = tmp_path / "deformation.json"
    blender("compare_connected_face_deformation.py", source, connected,
            deformation_report)
    deformation = json.loads(deformation_report.read_text())
    assert deformation["max_world_error_m"] < 1e-5

    source_frames, connected_frames = tmp_path / "source", tmp_path / "connected"
    blender("render_mouth_open.py", source, source_frames, "--phone-frame",
            "--neutral-only")
    blender("render_mouth_open.py", connected, connected_frames,
            "--phone-frame", "--neutral-only")
    for view in ("front", "side"):
        difference = np.abs(rgb(source_frames / f"mouth-{view}-neutral.png") -
                            rgb(connected_frames / f"mouth-{view}-neutral.png"))
        assert difference.max() <= 2
        assert difference.mean() < .001

    if all(shutil.which(tool) for tool in ("usdzip", "usdchecker", "usdcat")):
        usdz = tmp_path / "connected.usdz"
        blender("export_mouth_panel_usdz.py", connected, usdz,
                "--connected-face")
        with zipfile.ZipFile(usdz) as package:
            textures = sorted(name for name in package.namelist()
                              if name.startswith("textures/") and name.endswith(".png"))
        assert textures == [
            "textures/WB-forest-spirit-face-atlas.png",
            "textures/WB-forest-spirit-mouth-panel.png",
            "textures/WB-mobile-nearest-color.png",
        ]
        usd = subprocess.run(["usdcat", str(usdz)], capture_output=True, text=True)
        assert usd.returncode == 0, usd.stderr
        for texture in textures:
            assert f"@./{texture}@" in usd.stdout
        checked = subprocess.run(["usdchecker", "--arkit", str(usdz)],
                                 capture_output=True, text=True)
        assert checked.returncode == 0, checked.stdout + checked.stderr


def test_painted_oval_probe_exposes_side_stain(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    panel = tmp_path / "mouth-panel.blend"
    painted = tmp_path / "painted.blend"
    blender("build_mouth_surface_panel.py", SOURCE, VISIBLE, panel, "--extract")
    blender("build_mouth_paint_probe.py", panel, painted)
    source_frames, painted_frames = tmp_path / "source", tmp_path / "painted"
    blender("render_mouth_open.py", SOURCE, source_frames, "--neutral-only")
    blender("render_mouth_open.py", painted, painted_frames, "--neutral-only")
    front_delta = np.abs(rgb(source_frames / "mouth-front-neutral.png") -
                         rgb(painted_frames / "mouth-front-neutral.png"))
    side_delta = np.abs(rgb(source_frames / "mouth-side-neutral.png") -
                        rgb(painted_frames / "mouth-side-neutral.png"))
    assert front_delta[500:590, 300:550].mean() > 10
    # This dark side stripe is why the shader probe stays out of the App.
    assert side_delta[500:590, 300:550].mean() > 3


def test_smile_atlas_preserves_neutral_and_changes_mouth(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    panel, probe = tmp_path / "panel.blend", tmp_path / "smile-probe.blend"
    atlas, neutral = tmp_path / "smile-atlas.blend", tmp_path / "neutral-atlas.blend"
    blender("build_mouth_surface_panel.py", SOURCE, VISIBLE, panel, "--extract")
    blender("build_mouth_smile_probe.py", panel, probe)
    blender("bake_mouth_smile_probe.py", probe, atlas)
    packed = subprocess.run([
        shutil.which("blender"), "-b", str(atlas), "--python-expr",
        'import bpy; print("MOUTH_ATLAS_PACKED", '
        'bpy.data.images["mouth-panel-smile-atlas-v2"].packed_file is not None)',
    ], capture_output=True, text=True)
    assert packed.returncode == 0, packed.stdout + packed.stderr
    assert "MOUTH_ATLAS_PACKED True" in packed.stdout
    blender("select_mouth_texture_state.py", atlas, neutral, "neutral")
    source_frames, neutral_frames, smile_frames = (
        tmp_path / "source", tmp_path / "neutral", tmp_path / "smile")
    for blend, output in ((SOURCE, source_frames), (neutral, neutral_frames),
                          (atlas, smile_frames)):
        blender("render_mouth_open.py", blend, output, "--neutral-only")
    for view in ("front", "side"):
        before = rgb(source_frames / f"mouth-{view}-neutral.png")
        unchanged = rgb(neutral_frames / f"mouth-{view}-neutral.png")
        expressed = rgb(smile_frames / f"mouth-{view}-neutral.png")
        assert np.abs(before - unchanged).mean() < .01
        assert np.abs(before - unchanged).max() <= 2
        assert np.abs(unchanged - expressed).mean() > .05

    if shutil.which("usdzip") and shutil.which("usdchecker"):
        usdz = tmp_path / "mouth-panel.usdz"
        blender("export_mouth_panel_usdz.py", atlas, usdz)
        export = json.loads(usdz.with_suffix(".json").read_text())
        assert export["triangles"] == 14958
        assert export["bones"] == 31
        assert len(export["textures"]) == 3
        checked = subprocess.run(["usdchecker", "--arkit", str(usdz)],
                                 capture_output=True, text=True)
        assert checked.returncode == 0, checked.stdout + checked.stderr


def test_review_smile_profiles_preserve_neutral_texture(tmp_path):
    if not shutil.which("blender"):
        pytest.skip("Blender CLI is unavailable")
    source = CASE / "mouth-panel-smile-v1.blend"
    outputs = {}
    for name, flags in (("original", ()), ("bold", ("--bold-smile",)),
                        ("balanced", ("--balanced-smile",)),
                        ("surface_facing", ("--surface-facing-smile",)),
                        ("surface_facing_bold", ("--bold-smile", "--surface-facing-smile")),
                        ("side_corner", ("--bold-smile", "--surface-facing-smile",
                                         "--side-corner"))):
        target = tmp_path / name / "smile.blend"
        target.parent.mkdir()
        blender("bake_mouth_smile_probe.py", source, target, *flags)
        outputs[name] = target.parent
        report = json.loads(target.with_suffix(".json").read_text())
        assert report["smile_profile"] == ("original" if name == "original" else name + "_review")

    neutral_name = "mouth-panel-neutral-atlas-v2.png"
    smile_name = "mouth-panel-smile-atlas-v2.png"
    baseline_neutral = rgb(outputs["original"] / neutral_name)
    baseline_smile = rgb(outputs["original"] / smile_name)
    for name in ("bold", "balanced", "surface_facing", "surface_facing_bold",
                 "side_corner"):
        assert np.array_equal(rgb(outputs[name] / neutral_name), baseline_neutral)
        assert not np.array_equal(rgb(outputs[name] / smile_name), baseline_smile)
    assert not np.array_equal(rgb(outputs["side_corner"] / smile_name),
                              rgb(outputs["surface_facing_bold"] / smile_name))
    bold_darkening = np.maximum(0, baseline_neutral - rgb(outputs["bold"] / smile_name)).sum()
    facing_darkening = np.maximum(
        0, baseline_neutral - rgb(outputs["surface_facing_bold"] / smile_name)
    ).sum()
    assert .3 * bold_darkening < facing_darkening < .65 * bold_darkening
