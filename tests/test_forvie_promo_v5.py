"""Keep narration captions aligned with the visual story."""

import importlib.util
import sys
from pathlib import Path

from PIL import ImageChops


SCRIPTS = Path(__file__).resolve().parents[1] / "script"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("build_forvie_promo_v5", SCRIPTS / "build_forvie_promo_v5.py")
promo = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(promo)


def test_narration_fits_cut_and_caption_appears():
    assert all(start + promo.DURATIONS[key] <= 27 for key, start, _ in promo.LINES)
    assert all((promo.VOICE / f"{key}-edge.mp3").exists() for key, _, _ in promo.LINES)
    art = promo.visual.assets()
    assert ImageChops.difference(
        promo.caption_frame(1, art), promo.visual.render(1, art)
    ).getbbox() is not None
    assert ImageChops.difference(
        promo.caption_frame(22.7, art), promo.visual.render(22.7, art)
    ).getbbox() is None
