"""Check the user-facing iOS brand asset before Xcode compiles it."""

import json
import plistlib
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps/ios/WildboundApp"
ICON_SET = APP / "Assets.xcassets/AppIcon.appiconset"


def test_forvie_app_icon_is_opaque_square_and_referenced():
    contents = json.loads((ICON_SET / "Contents.json").read_text())
    images = contents["images"]
    assert len(images) == 1
    assert images[0]["idiom"] == "universal"
    assert images[0]["platform"] == "ios"

    png = (ICON_SET / images[0]["filename"]).read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    width, height, bit_depth, color_type = struct.unpack(">IIBB", png[16:26])
    assert (width, height, bit_depth, color_type) == (1024, 1024, 8, 2)

    with (APP / "Info.plist").open("rb") as file:
        info = plistlib.load(file)
    assert info["CFBundleDisplayName"] == "Forvie"
