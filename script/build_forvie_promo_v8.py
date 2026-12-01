"""Expand the outdoor partnership section of the Forvie film."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build_forvie_promo as base
import build_forvie_promo_v4 as comic
import build_forvie_promo_v6 as film


OUT = Path(__file__).resolve().parents[1] / "artifacts/forvie-promo-v1"
OLD = comic.OLD
W, H, FPS, DURATION = 1280, 720, 24, 36
DARK, IVORY = comic.DARK, comic.IVORY


def assets() -> dict[str, Image.Image]:
    a = film.assets()
    a["home"] = Image.open(OUT / "home-touch-wide.png").convert("RGB")
    a["rest"] = Image.open(comic.OLD / "06-ride-rest.png").convert("RGB")
    return a


def render(t: float, a: dict[str, Image.Image]) -> Image.Image:
    if t < 6:
        return film.render(t, a)
    if t < 9:
        page = Image.new("RGB", (W, H), DARK)
        comic.put(page, a["home"], (18, 18, 1244, 684))
        if t > 7.4:
            # Touch and play get their own comic detail beat.
            phone = a["home"].crop((315, 220, 910, 790))
            comic.put(page, phone, (58, 283, 384, 371), (t - 7.4) / .5)
        return page
    if t < 13:
        page = Image.new("RGB", (W, H), DARK)
        comic.put(page, a["rest"], (18, 18, 805, 684))
        if t > 10.5:
            woman = a["rest"].crop((220, 250, 900, 960))
            fox = a["rest"].crop((45, 820, 815, 1430))
            comic.put(page, woman, (843, 18, 419, 330), (t - 10.5) / .45, True)
            comic.put(page, fox, (843, 369, 419, 333), (t - 11.1) / .45, True)
            d = ImageDraw.Draw(page)
            if t > 10.95:
                d.rounded_rectangle((880, 35, 1070, 88), radius=12, fill=IVORY)
                d.text((975, 62), "FORVIE?", font=ImageFont.truetype(base.FONT, 25), fill=DARK, anchor="mm")
            if t > 11.65:
                d.rounded_rectangle((900, 390, 1108, 444), radius=12, fill=IVORY)
                d.text((1004, 417), "I'M HERE.", font=ImageFont.truetype(base.FONT, 24), fill=DARK, anchor="mm")
        return page
    if t < 18:
        return comic.render(9 + (t - 13), a)
    if t < 24:
        return comic.render(14 + (t - 18) * 5 / 6, a)
    if t < 28:
        return comic.render(19 + (t - 24) * 3.5 / 4, a)
    if t < 32:
        return film.render(22.5 + (t - 28) * 3.5 / 4, a)
    return film.render(26, a)


if __name__ == "__main__":
    for time in (6.5, 8, 9.5, 11.3, 12.2, 16, 21, 26, 30, 34):
        render(time, assets()).save(OUT / f"v8-preview-{time:g}.png")
