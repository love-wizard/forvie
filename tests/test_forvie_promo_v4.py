"""Check the quieter comic cut's chapter composition and locked scenery."""

import importlib.util
import sys
from pathlib import Path

from PIL import ImageChops


SCRIPTS = Path(__file__).resolve().parents[1] / "script"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("build_forvie_promo_v4", SCRIPTS / "build_forvie_promo_v4.py")
promo = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(promo)


def test_quiet_cut_has_widescreen_story_and_stable_summit():
    art = promo.assets()
    for second in (2, 7.8, 11.5, 16.5, 20, 23.5, 26):
        assert promo.render(second, art).size == (1280, 720)
    assert ImageChops.difference(promo.render(19.5, art), promo.render(21, art)).getbbox() is None
    assert ImageChops.difference(promo.render(20, art), promo.render(23.5, art)).getbbox() is not None
