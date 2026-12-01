"""End the Forvie comic by folding the shared trail into its phone home."""

from __future__ import annotations

import sys

from PIL import Image, ImageDraw, ImageFont

import build_forvie_promo as base
import build_forvie_promo_v4 as previous
import build_forvie_promo_v5 as narrator


OUT, OLD = previous.OUT, previous.OLD
W, H, FPS, DURATION = 1280, 720, 24, 30
DARK, IVORY, GOLD = previous.DARK, previous.IVORY, previous.GOLD
SCREEN = (469, 37, 347, 644)


def assets() -> dict[str, Image.Image]:
    art = previous.assets()
    art["phone_home"] = Image.open(OUT / "phone-home-wide.png").convert("RGB")
    return art


def blend(background: Image.Image, foreground: Image.Image, amount: float) -> Image.Image:
    return Image.blend(background, foreground, max(0, min(1, amount)))


def render(t: float, art: dict[str, Image.Image]) -> Image.Image:
    if t < 22.5:
        return previous.render(t, art)
    home = base.cover(art["phone_home"], (W, H))
    if t < 26:
        # The wide comic panel narrows until its border matches the phone's
        # screen. The illustrated companion remains inside the new frame.
        start = (18, 18, 1244, 684)
        target = SCREEN
        shrink = previous.reveal((t - 22.5) / 1.55)
        page = blend(previous.render(20, art), home, shrink)
        x = round(start[0] + (target[0] - start[0]) * shrink)
        y = round(start[1] + (target[1] - start[1]) * shrink)
        width = round(start[2] + (target[2] - start[2]) * shrink)
        height = round(start[3] + (target[3] - start[3]) * shrink)
        if t < 24.55:
            panel = base.cover(art["summit"], (width, height))
            opacity = 1 - previous.reveal((t - 24.05) / .5)
            if opacity > 0:
                mask = Image.new("L", (width, height), round(255 * opacity))
                page.paste(panel, (x, y), mask)
                d = ImageDraw.Draw(page)
                d.rectangle((x, y, x + width - 1, y + height - 1), outline=IVORY, width=max(1, round(3 * opacity)))
        return page
    page = home.copy()
    overlay = Image.new("RGBA", (W, H), (4, 12, 20, 185))
    page.paste(overlay, (0, 0), overlay)
    d = ImageDraw.Draw(page)
    d.text((640, 290), "FORVIE", font=ImageFont.truetype(base.SERIF, 118), fill=IVORY, anchor="mm")
    d.line((439, 361, 841, 361), fill=GOLD, width=2)
    d.text((640, 418), "A life that grows with yours.", font=ImageFont.truetype(base.FONT, 41), fill=IVORY, anchor="mm")
    return page


def main(version: str = "v6") -> None:
    narrator.visual = sys.modules[__name__]
    narrator.LINES[-1] = ("07", 26.0, "")
    narrator.main(version)


if __name__ == "__main__":
    main()
