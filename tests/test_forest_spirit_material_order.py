"""Guard the material order used by the iOS facial texture switch."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest


ASSETS = Path(__file__).resolve().parents[1] / "apps/ios/WildboundApp/Assets"


def material_bindings(asset: str) -> list[str]:
    if not shutil.which("usdcat"):
        pytest.skip("usdcat is unavailable")
    result = subprocess.run(
        ["usdcat", str(ASSETS / asset)], capture_output=True, text=True, check=True
    )
    return re.findall(r"^\s+rel material:binding = </root/_materials/([^>]+)>",
                      result.stdout, re.MULTILINE)


def test_shipped_and_mouth_preview_face_material_slots():
    assert material_bindings("ForestSpirit.usdz") == [
        "WB_Forest_Spirit_face_material",
        "WB_mobile_nearest_surface_material",
    ]
    assert material_bindings("ForestSpiritMouthPanelPreview.usdz") == [
        "WB_mobile_nearest_surface_material",
        "WB_Forest_Spirit_face_material",
        "WB_mouth_smile_diagnostic",
    ]
