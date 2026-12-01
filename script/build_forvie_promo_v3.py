"""Render Forvie's 30-second widescreen motion comic with character motion."""

from __future__ import annotations

import argparse
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build_forvie_promo as old


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/forvie-promo-v1"
ART = ROOT / "artifacts/promo-comic-v4"
W, H, FPS, DURATION = 1280, 720, 24, 30
PAPER, INK, GOLD = old.PAPER, old.INK, old.GOLD
FONT, SERIF = old.FONT, old.SERIF


def clamp(v: float) -> float:
    return max(0.0, min(1.0, v))


def ease(v: float) -> float:
    v = clamp(v)
    return v * v * (3 - 2 * v)


def artwork() -> dict[str, Image.Image]:
    paths = {
        "empty": OUT / "birth-empty-wide.png",
        "egg": ART / "00-egg-cutout.png",
        "hatch": ART / "02-hatch.png",
        "meet": ART / "12-first-meeting.png",
        "run": ART / "03-run.png",
        "ride": ART / "05-ride.png",
        "snow_walk": ART / "08-snow-after.png",
        "snow_before": ART / "13-snow-close-before.png",
        "snow_after": ART / "14-snow-close-after.png",
        "summit": OUT / "summit-wide.png",
        "leap_bg": OUT / "leap-empty.png",
        "fox": OUT / "fox-leap-cutout.png",
        "portal": ART / "00-empty-nest.png",
        "inside": ART / "11-inside.png",
    }
    return {key: Image.open(path).convert("RGBA" if key in ("egg", "fox") else "RGB") for key, path in paths.items()}


def frame_base() -> Image.Image:
    return Image.new("RGB", (W, H), PAPER)


def put_panel(im: Image.Image, source: Image.Image, box: tuple[int, int, int, int], pan: float = .5, reveal: float = 1.0, direction: str = "left") -> None:
    x, y, w, h = box
    picture = old.cover(source.convert("RGB"), (w, h), pan, 1.0)
    shown = max(1, round(w * clamp(reveal)))
    if direction == "right":
        im.paste(picture.crop((w - shown, 0, w, h)), (x + w - shown, y))
        border = (x + w - shown, y, x + w, y + h)
    else:
        im.paste(picture.crop((0, 0, shown, h)), (x, y))
        border = (x, y, x + shown, y + h)
    ImageDraw.Draw(im).rectangle(border, outline=INK, width=5)


def put_sprite(im: Image.Image, source: Image.Image, center: tuple[float, float], width: int, angle: float = 0, opacity: float = 1) -> None:
    height = round(source.height * width / source.width)
    sprite = source.resize((width, height), Image.Resampling.LANCZOS)
    if angle:
        sprite = sprite.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    if opacity < 1:
        alpha = sprite.getchannel("A").point(lambda a: round(a * opacity))
        sprite.putalpha(alpha)
    x, y = center
    im.paste(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)), sprite)


def text(im: Image.Image, value: str, at: tuple[int, int], size: int, color=INK, anchor="lt", serif=False) -> None:
    font = ImageFont.truetype(SERIF if serif else FONT, size)
    ImageDraw.Draw(im).text(at, value, font=font, fill=color, anchor=anchor)


def tag(im: Image.Image, value: str, at: tuple[int, int], width: int) -> None:
    x, y = at
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x, y, x + width, y + 46), radius=6, fill=PAPER, outline=INK, width=3)
    text(im, value, (x + 13, y + 9), 23)


def page(im: Image.Image, value: str) -> None:
    text(im, value, (1245, 690), 17, INK, "ra")


def birth(t: float, a: dict[str, Image.Image]) -> Image.Image:
    im = frame_base()
    put_panel(im, a["empty"], (24, 28, 1232, 652))
    d = ImageDraw.Draw(im)
    d.rectangle((24, 28, 1256, 91), fill=INK)
    text(im, "HEARTBEAT    SLEEP    STEPS    ELEVATION", (52, 43), 23, GOLD)
    growth = ease((t - .35) / 1.65)
    if growth > 0:
        width = round(80 + 300 * growth)
        # The egg alone rocks twice, less than two degrees. The page stays locked.
        rock = 0.0
        if 3.1 < t < 5.3:
            rock = 1.65 * math.sin((t - 3.1) * math.pi * 3.0) * math.sin(math.pi * (t - 3.1) / 2.2)
        put_sprite(im, a["egg"], (375, 452 - 20 * (1 - growth)), width, rock)
    # A few data lights travel toward the egg on the already drawn signal paths.
    if .3 < t < 5.6:
        for i, y0 in enumerate((315, 363, 410, 454, 506)):
            progress = ((t * .38 + i * .19) % 1.0)
            x = 1010 - 595 * progress
            y = y0 + 18 * math.sin(progress * math.pi)
            radius = 3 + (i % 2)
            d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(255, 232, 154))
    if t >= 5.3:
        reveal = ease((t - 5.3) / .42)
        put_panel(im, a["hatch"], (887, 230, 314, 374), .5, reveal, "right")
        if t > 5.8:
            tag(im, "HELLO, LITTLE ONE", (55, 583), 267)
    page(im, "01 / 05")
    return im


def motion(t: float, a: dict[str, Image.Image]) -> Image.Image:
    im = frame_base()
    text(im, "THE FIRST DAYS", (37, 18), 30)
    # Each page beat gives one experience the hero panel instead of holding
    # three equal columns for six seconds.
    beats = [
        (7, 9.5, "meet", "FIRST HELLO", "run"),
        (9.5, 12, "run", "SIDE BY SIDE", "meet"),
        (12, 15, "ride", "FURTHER AFIELD", "run"),
    ]
    start, _, hero, title, detail = next(b for b in beats if t < b[1])
    reveal = ease((t - start) / .55)
    put_panel(im, a[hero], (31, 85, 781, 580), .48, reveal)
    put_panel(im, a[detail], (829, 85, 420, 280), .52, ease((t - start - .25) / .5), "right")
    next_art = a["ride" if hero != "ride" else "snow_walk"]
    put_panel(im, next_art, (829, 382, 420, 283), .5, ease((t - start - .55) / .5), "right")
    if t - start > .65:
        tag(im, title, (50, 598), 280)
    page(im, "02 / 05")
    return im


def snow(t: float, a: dict[str, Image.Image]) -> Image.Image:
    im = frame_base()
    text(im, "WE GROW AS WE GO", (37, 18), 30)
    if t < 17.1:
        put_panel(im, a["snow_walk"], (31, 87, 782, 578))
        put_panel(im, a["snow_before"], (830, 87, 419, 578), .5, ease((t - 15.25) / .6), "right")
        tag(im, "THE CLIMB", (51, 599), 208)
    elif t < 20.5:
        put_panel(im, a["snow_before"], (31, 87, 600, 578), .5)
        put_panel(im, a["snow_after"], (648, 87, 601, 578), .5, ease((t - 17.4) / .8), "right")
        tag(im, "ON THE WAY UP", (47, 601), 271)
        if t > 18.3:
            tag(im, "AFTER THE SUMMIT", (655, 601), 310)
    else:
        # The white ruff gets one close beat so its change reads at phone size.
        put_panel(im, a["snow_after"], (31, 87, 1218, 578), .5, ease((t - 20.5) / .4))
        tag(im, "LOOK HOW WE'VE GROWN", (48, 601), 375)
    page(im, "03 / 05")
    return im


def horizon(t: float, a: dict[str, Image.Image]) -> Image.Image:
    im = frame_base()
    put_panel(im, a["summit"], (24, 26, 1232, 661))
    if t < 22.65:
        d = ImageDraw.Draw(im)
        d.rectangle((24, 26, 1256, 119), fill=INK)
        text(im, "TOGETHER, INTO THE WORLD", (640, 73), 37, PAPER, "mm")
    else:
        # A compact memory panel appears, then the landscape has room to land.
        if t < 23.7:
            put_panel(im, a["snow_after"], (968, 283, 244, 345), .52, ease((t - 22.65) / .45), "right")
        else:
            text(im, "TOGETHER, INTO THE WORLD", (640, 75), 36, PAPER, "mm")
    page(im, "04 / 05")
    return im


def return_home(t: float, a: dict[str, Image.Image]) -> Image.Image:
    im = frame_base()
    if t < 27.65:
        put_panel(im, a["leap_bg"], (29, 33, 590, 648), .10)
        put_panel(im, a["portal"], (638, 33, 613, 648), .42)
        if t > 26.85:
            put_panel(im, a["inside"], (638, 33, 613, 648), .38, ease((t - 26.85) / .45), "right")
        travel = ease((t - 25.15) / 2.15)
        if travel > 0 and travel < 1:
            width = round(380 * (1 - travel) + 75 * travel)
            x = 100 + 405 * travel
            y = 410 - 188 * math.sin(travel * math.pi / 2)
            put_sprite(im, a["fox"], (x, y), width, 0, 1 - .55 * ease((travel - .79) / .21))
        if t > 26.4:
            tag(im, "ALWAYS WITH YOU", (672, 606), 302)
    else:
        put_panel(im, a["summit"], (24, 26, 1232, 661))
        overlay = Image.new("RGBA", (1232, 661), (6, 17, 24, 178))
        im.paste(overlay, (24, 26), overlay)
        d = ImageDraw.Draw(im)
        d.text((640, 265), "FORVIE", font=ImageFont.truetype(SERIF, 117), fill=PAPER, anchor="mm")
        d.line((422, 340, 858, 340), fill=GOLD, width=3)
        d.text((640, 405), "A life that grows with yours.", font=ImageFont.truetype(FONT, 42), fill=PAPER, anchor="mm")
    page(im, "05 / 05")
    return im


def render(t: float, a: dict[str, Image.Image]) -> Image.Image:
    if t < 7:
        return birth(t, a)
    if t < 15:
        return motion(t, a)
    if t < 21.5:
        return snow(t, a)
    if t < 25:
        return horizon(t, a)
    return return_home(t, a)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--still", type=float)
    args = parser.parse_args()
    a = artwork()
    if args.still is not None:
        render(args.still, a).save(OUT / f"v3-preview-{args.still:g}.png")
        return
    silent = OUT / "forvie-growth-comic-30s-16x9-v3-silent.mp4"
    final = OUT / "forvie-growth-comic-30s-16x9-v3.mp4"
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", str(silent)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        for n in range(FPS * DURATION):
            proc.stdin.write(render(n / FPS, a).tobytes())
        proc.stdin.close()
        error = proc.stderr.read().decode() if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(error[-2000:])
    subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-stream_loop", "-1", "-i", str(ART / "soundtrack-v4.wav"), "-t", "30", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "afade=t=out:st=28:d=2", "-movflags", "+faststart", str(final)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(final)


if __name__ == "__main__":
    main()
