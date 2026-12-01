"""Render the 16:9 Forvie motion-comic promo from approved artwork."""

from __future__ import annotations

import argparse
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "artifacts/promo-comic-v4"
OUT = ROOT / "artifacts/forvie-promo-v1"
FPS = 24
W, H = 1280, 720
DURATION = 32
PAPER = (238, 228, 207)
INK = (13, 24, 31)
GOLD = (245, 190, 99)
FONT = "/System/Library/Fonts/Avenir Next.ttc"
SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"


def smooth(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def load_art() -> dict[str, Image.Image]:
    files = {
        "birth": OUT / "birth-wide.png",
        "summit": OUT / "summit-wide.png",
        "hatch": OLD / "02-hatch.png",
        "meet": OLD / "12-first-meeting.png",
        "run": OLD / "03-run.png",
        "ride": OLD / "05-ride.png",
        "snow_before": OLD / "13-snow-close-before.png",
        "snow_after": OLD / "14-snow-close-after.png",
        "snow_walk": OLD / "08-snow-after.png",
        "leap": OLD / "10-leap.png",
        "inside": OLD / "11-inside.png",
    }
    return {name: Image.open(path).convert("RGB") for name, path in files.items()}


def cover(img: Image.Image, size: tuple[int, int], pan: float = 0.5, zoom: float = 1.0) -> Image.Image:
    """Fill a comic panel, then move gently through the oversized artwork."""
    width, height = size
    scale = max(width / img.width, height / img.height) * zoom
    scaled = img.resize((math.ceil(img.width * scale), math.ceil(img.height * scale)), Image.Resampling.LANCZOS)
    overflow_x = max(0, scaled.width - width)
    overflow_y = max(0, scaled.height - height)
    left = round(overflow_x * pan)
    top = round(overflow_y * pan)
    return scaled.crop((left, top, left + width, top + height))


def panel(canvas: Image.Image, art: Image.Image, rect: tuple[int, int, int, int], pan: float = 0.5, zoom: float = 1.0) -> None:
    x, y, width, height = rect
    canvas.paste(cover(art, (width, height), pan, zoom), (x, y))
    d = ImageDraw.Draw(canvas)
    d.rectangle((x, y, x + width - 1, y + height - 1), outline=INK, width=6)


def label(canvas: Image.Image, text: str, xy: tuple[int, int], size: int = 30, color=PAPER, anchor: str | None = None) -> None:
    ImageDraw.Draw(canvas).text(xy, text, font=ImageFont.truetype(FONT, size), fill=color, anchor=anchor, stroke_width=0)


def caption(canvas: Image.Image, text: str, rect: tuple[int, int, int, int]) -> None:
    x, y, width, height = rect
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x, y, x + width, y + height), radius=8, fill=PAPER, outline=INK, width=3)
    d.text((x + 18, y + height // 2), text, font=ImageFont.truetype(FONT, 25), fill=INK, anchor="lm")


def page_number(canvas: Image.Image, n: str) -> None:
    label(canvas, n, (1238, 689), 17, INK, "ra")


def render_frame(t: float, art: dict[str, Image.Image]) -> Image.Image:
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    if t < 8.0:
        p = t / 8.0
        # Hold the camera perfectly still. The hatch reveal supplies the motion;
        # moving the entire artwork made the original cut look shaky.
        panel(im, art["birth"], (27, 55, 1226, 610), 0.5, 1.0)
        d.rectangle((27, 55, 1253, 118), fill=INK)
        label(im, "HEARTBEAT  ·  SLEEP  ·  STEPS  ·  ELEVATION", (57, 74), 25, GOLD)
        if t > 4.8:
            a = smooth((t - 4.8) / 0.5)
            if a > 0.03:
                inset = Image.new("RGB", (315, 345), PAPER)
                panel(inset, art["hatch"], (0, 0, 315, 345), 0.50, 1.0)
                im.paste(inset, (890, 259))
                caption(im, "A LIFE BEGINS", (59, 568, 282, 52))
        page_number(im, "01 / 05")
    elif t < 14.5:
        p = (t - 8) / 6.5
        label(im, "THE FIRST DAYS", (43, 19), 31, INK)
        gap = 17
        widths = [394, 394, 394]
        x = 32
        for i, (key, cap) in enumerate((("meet", "FIRST HELLO"), ("run", "RUN TOGETHER"), ("ride", "FURTHER AFIELD"))):
            reveal = smooth((p * 3.7 - i * 0.62) / 0.9)
            if reveal > 0:
                h = round(552 * reveal)
                panel(im, art[key], (x, 92, widths[i], h), 0.5, 1.0)
                if reveal > 0.82:
                    caption(im, cap, (x + 14, 581, widths[i] - 28, 45))
            x += widths[i] + gap
        page_number(im, "02 / 05")
    elif t < 21:
        p = (t - 14.5) / 6.5
        label(im, "WE CHANGE AS WE GO", (43, 17), 32, INK)
        panel(im, art["snow_before"], (32, 86, 384, 536), 0.5, 1.0)
        panel(im, art["snow_walk"], (430, 86, 384, 536), 0.5, 1.0)
        panel(im, art["snow_after"], (828, 86, 420, 536), 0.5, 1.0)
        caption(im, "BEFORE THE SNOW", (45, 565, 346, 47))
        if p > 0.45:
            caption(im, "AFTER THE CLIMB", (842, 565, 363, 47))
        page_number(im, "03 / 05")
    elif t < 26:
        p = (t - 21) / 5
        panel(im, art["summit"], (27, 27, 1226, 665), 0.5, 1.0)
        d.rectangle((27, 27, 1253, 120), fill=INK)
        label(im, "THE WORLD IS BIGGER TOGETHER", (640, 75), 36, PAPER, "mm")
        page_number(im, "04 / 05")
    else:
        p = (t - 26) / 6
        if p < 0.43:
            panel(im, art["leap"], (28, 30, 599, 658), 0.5, 1.0)
            panel(im, art["inside"], (645, 30, 607, 658), 0.5, 1.0)
            caption(im, "AND ALWAYS WITH YOU", (687, 602, 400, 52))
        else:
            panel(im, art["summit"], (28, 30, 1224, 658), 0.5, 1.0)
            overlay = Image.new("RGBA", (1224, 658), (6, 17, 24, 174))
            im.paste(overlay, (28, 30), overlay)
            sd = ImageDraw.Draw(im)
            sd.text((640, 252), "FORVIE", font=ImageFont.truetype(SERIF, 112), fill=PAPER, anchor="mm")
            sd.line((430, 334, 850, 334), fill=GOLD, width=3)
            sd.text((640, 400), "A life that grows with yours.", font=ImageFont.truetype(FONT, 41), fill=PAPER, anchor="mm")
        page_number(im, "05 / 05")
    return im


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--still", type=float, help="Write a single frame at this second")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    art = load_art()
    if args.still is not None:
        render_frame(args.still, art).save(OUT / f"preview-{args.still:g}.png")
        return
    silent = OUT / "forvie-growth-comic-32s-16x9-v2-silent.mp4"
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", str(silent)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        for frame in range(DURATION * FPS):
            proc.stdin.write(render_frame(frame / FPS, art).tobytes())
        proc.stdin.close()
        error = proc.stderr.read().decode() if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(error[-2000:])
    final = OUT / "forvie-growth-comic-32s-16x9-v2.mp4"
    subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-stream_loop", "-1", "-i", str(OLD / "soundtrack-v4.wav"), "-t", str(DURATION), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "afade=t=out:st=30:d=2", "-movflags", "+faststart", str(final)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(final)


if __name__ == "__main__":
    main()
