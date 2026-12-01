"""Check that a full-size egg is visible immediately and hatches in place."""

import importlib.util
import sys
from pathlib import Path

from PIL import ImageChops, ImageStat


SCRIPTS = Path(__file__).resolve().parents[1] / "script"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("build_forvie_promo_v6", SCRIPTS / "build_forvie_promo_v6.py")
film = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(film)


def test_egg_is_present_on_first_frame_and_hatches():
    art = film.assets()
    first = film.render(0, art)
    before_hatch = film.render(3.5, art)
    hatched = film.render(5.6, art)
    egg_area = (200, 190, 570, 630)
    # Signal lights move, but the full-sized egg remains in the same place.
    early_delta = ImageStat.Stat(ImageChops.difference(
        first.crop(egg_area), before_hatch.crop(egg_area)
    )).mean
    hatch_delta = ImageStat.Stat(ImageChops.difference(
        first.crop(egg_area), hatched.crop(egg_area)
    )).mean
    assert max(early_delta) < max(hatch_delta)
    assert max(hatch_delta) > 20
