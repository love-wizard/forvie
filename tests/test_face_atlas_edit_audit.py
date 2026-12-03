"""The atlas gate catches UV drift, unrelated repainting and alpha changes."""

import importlib.util
from pathlib import Path

from PIL import Image


SCRIPT = Path(__file__).resolve().parents[1] / "script/audit-face-atlas-edit.py"
ROOT = SCRIPT.parents[1]
spec = importlib.util.spec_from_file_location("face_atlas_edit_audit", SCRIPT)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def image(path, color=(10, 20, 30, 255), size=(8, 8)):
    Image.new("RGBA", size, color).save(path)


def test_accepts_only_permitted_eye_color_change(tmp_path):
    base, edit = tmp_path / "base.png", tmp_path / "edit.png"
    image(base)
    with Image.open(base) as source:
        altered = source.copy()
    altered.putpixel((2, 2), (30, 20, 10, 255))
    altered.save(edit)
    result = module.audit(base, edit, [(1, 1, 4, 4)])
    assert result["status"] == "passed"
    assert (result["changed_inside"], result["changed_outside"],
            result["alpha_changed"]) == (1, 0, 0)


def test_rejects_changed_unrelated_pixels_and_alpha(tmp_path):
    base, edit = tmp_path / "base.png", tmp_path / "edit.png"
    image(base)
    with Image.open(base) as source:
        altered = source.copy()
    altered.putpixel((2, 2), (30, 20, 10, 255))
    altered.putpixel((7, 7), (30, 20, 10, 255))
    altered.save(edit)
    result = module.audit(base, edit, [(1, 1, 4, 4)])
    assert result["status"] == "rejected"
    assert result["reason"] == "pixels_outside_allowed_area"
    assert result["first_outside"] == [7, 7]
    altered.putpixel((2, 2), (30, 20, 10, 200))
    altered.save(edit)
    result = module.audit(base, edit, [(1, 1, 4, 4)])
    assert result["reason"] == "alpha_changed"


def test_rejects_changed_dimensions_before_pixel_comparison(tmp_path):
    base, edit = tmp_path / "base.png", tmp_path / "edit.png"
    image(base)
    image(edit, size=(9, 9))
    result = module.audit(base, edit, [(1, 1, 4, 4)])
    assert result["status"] == "rejected"
    assert result["reason"] == "atlas_dimensions_changed"


def test_existing_half_eye_asset_changes_only_eye_regions():
    base = ROOT / "art/forest01/candidates/expression-puzzled-v1/base-face-atlas.png"
    half = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritFaceHalfSleepyPreview.png"
    result = module.audit(base, half, [(120, 320, 320, 640), (120, 640, 320, 890)])
    assert result["status"] == "passed"
    assert result["changed_inside"] > 40_000
    assert result["changed_outside"] == result["alpha_changed"] == 0
