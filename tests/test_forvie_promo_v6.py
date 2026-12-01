"""Check the trail-to-phone transition and final timing."""

import importlib.util
import sys
from pathlib import Path

from PIL import ImageChops


SCRIPTS = Path(__file__).resolve().parents[1] / "script"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("build_forvie_promo_v6", SCRIPTS / "build_forvie_promo_v6.py")
promo = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(promo)


def test_trail_folds_into_phone_before_title():
    art = promo.assets()
    frames = [promo.render(t, art) for t in (22.5, 23.2, 24.0, 24.3, 25, 27)]
    assert all(frame.size == (1280, 720) for frame in frames)
    assert all(ImageChops.difference(a, b).getbbox() for a, b in zip(frames, frames[1:]))
    assert promo.SCREEN[0] < 640 < promo.SCREEN[0] + promo.SCREEN[2]
    assert 26.0 + promo.narrator.DURATIONS["07"] < promo.DURATION
