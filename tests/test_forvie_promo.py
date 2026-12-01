"""Smoke checks for the finished Forvie comic's five distinct chapters."""

import importlib.util
from pathlib import Path

from PIL import ImageChops, ImageStat


SCRIPT = Path(__file__).resolve().parents[1] / "script/build_forvie_promo.py"
spec = importlib.util.spec_from_file_location("build_forvie_promo", SCRIPT)
promo = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(promo)


def test_story_has_five_distinct_widescreen_chapters():
    artwork = promo.load_art()
    frames = [promo.render_frame(t, artwork) for t in (6, 11, 18, 23, 30)]
    assert all(frame.size == (1280, 720) for frame in frames)
    for before, after in zip(frames, frames[1:]):
        difference = ImageChops.difference(before, after)
        assert max(ImageStat.Stat(difference).mean) > 15


def test_camera_is_locked_between_transitions():
    artwork = promo.load_art()
    for first, second in ((1.0, 2.0), (21.5, 22.5), (26.2, 27.2)):
        assert ImageChops.difference(
            promo.render_frame(first, artwork), promo.render_frame(second, artwork)
        ).getbbox() is None
