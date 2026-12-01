"""Checks that the new motion comic animates subjects without camera shake."""

import importlib.util
import sys
from pathlib import Path

from PIL import ImageChops


SCRIPTS = Path(__file__).resolve().parents[1] / "script"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("build_forvie_promo_v3", SCRIPTS / "build_forvie_promo_v3.py")
promo = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(promo)


def test_five_acts_and_stable_background():
    art = promo.artwork()
    frames = [promo.render(t, art) for t in (4, 8.5, 19, 23, 26.5, 29)]
    assert all(im.size == (1280, 720) for im in frames)
    # The woman and forest stay locked while only the egg and data lights move.
    left = promo.render(3.7, art).crop((1020, 120, 1240, 550))
    right = promo.render(4.0, art).crop((1020, 120, 1240, 550))
    assert ImageChops.difference(left, right).getbbox() is None
    # The fox really moves through the jump sequence.
    first = promo.render(25.5, art)
    second = promo.render(26.5, art)
    assert ImageChops.difference(first, second).getbbox() is not None
