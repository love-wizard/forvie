"""A restrained 27-second Forvie comic cut, without the phone jump."""

from __future__ import annotations

import argparse
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build_forvie_promo as base
import build_forvie_promo_v3 as previous


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/forvie-promo-v1"
OLD = ROOT / "artifacts/promo-comic-v4"
W, H, FPS, DURATION = 1280, 720, 24, 27
DARK = (9, 20, 28)
IVORY = (242, 231, 210)
GOLD = (233, 178, 94)


def reveal(x: float) -> float:
    return previous.ease(x)


def put(im: Image.Image, art: Image.Image, rect: tuple[int, int, int, int], progress: float = 1.0, from_right: bool = False, pan: float = .5) -> None:
    x, y, width, height = rect
    image = base.cover(art.convert("RGB"), (width, height), pan)
    shown = round(width * reveal(progress))
    if shown <= 0:
        return
    if from_right:
        im.paste(image.crop((width - shown, 0, width, height)), (x + width - shown, y))
    else:
        im.paste(image.crop((0, 0, shown, height)), (x, y))
    d = ImageDraw.Draw(im)
    d.rectangle((x, y, x + width - 1, y + height - 1), outline=IVORY, width=3)


def assets() -> dict[str, Image.Image]:
    a = previous.artwork()
    a["snow_after"] = Image.open(OUT / "snow-grown-v4.png").convert("RGB")
    a["hatch_wide"] = Image.open(OUT / "hatch-wide-v7.png").convert("RGB")
    return a


def render(t: float, a: dict[str, Image.Image]) -> Image.Image:
    im = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(im)
    if t < 6:
        put(im, a["empty"], (18, 18, 1244, 684))
        angle = 0.0
        if 3.0 < t < 4.7:
            angle = 1.25 * math.sin((t - 3) * math.pi * 2.0) * math.sin(math.pi * (t - 3) / 1.7)
        # The egg is full-sized from frame one; only its shell rocks.
        previous.put_sprite(im, a["egg"], (375, 460), 375, angle)
        if .5 < t < 5:
            for i, y in enumerate((285, 344, 401, 458, 515)):
                p = ((t * .37 + .18 * i) % 1)
                x = 1035 - 625 * p
                d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(255, 225, 143))
        if t >= 4.6:
            hatched = Image.new("RGB", (W, H), DARK)
            put(hatched, a["hatch_wide"], (18, 18, 1244, 684))
            im = Image.blend(im, hatched, reveal((t - 4.6) / .75))
    elif t < 9:
        # The birth opens into a two-panel moment, then the first touch.
        put(im, a["hatch"], (25, 26, 465, 667), min(1, (t - 6) / .4))
        put(im, a["meet"], (508, 26, 747, 667), (t - 6.3) / .55, True)
    elif t < 14:
        # Three panels arrive as three remembered experiences.
        beats = (("run", 28), ("ride", 436), ("snow_walk", 844))
        for i, (key, x) in enumerate(beats):
            p = (t - 9 - 1.35 * i) / .55
            put(im, a[key], (x, 31, 392, 658), p, bool(i % 2))
    elif t < 19:
        # Matched closeups make the new pale winter ruff easy to see.
        put(im, a["snow_before"], (25, 27, 604, 665))
        put(im, a["snow_after"], (648, 27, 607, 665), (t - 15.4) / .7, True)
        if t > 17.6:
            # A small detail frame focuses on the grown coat rather than
            # attaching a textual reward to every past activity.
            detail = base.cover(a["snow_after"], (365, 265), .44)
            im.paste(detail, (858, 384))
            d.rectangle((858, 384, 1222, 648), outline=IVORY, width=7)
    elif t < 22.5:
        put(im, a["summit"], (18, 18, 1244, 684))
    elif t < 24.5:
        # One match cut: together outside, still together on the phone.
        put(im, a["summit"], (25, 26, 710, 667))
        put(im, a["inside"], (755, 26, 500, 667), (t - 22.7) / .7, True, .34)
    else:
        put(im, a["summit"], (18, 18, 1244, 684))
        overlay = Image.new("RGBA", (1244, 684), (4, 12, 20, 195))
        im.paste(overlay, (18, 18), overlay)
        d = ImageDraw.Draw(im)
        d.text((640, 294), "FORVIE", font=ImageFont.truetype(base.SERIF, 116), fill=IVORY, anchor="mm")
        d.line((446, 366, 834, 366), fill=GOLD, width=2)
        d.text((640, 422), "A life that grows with yours.", font=ImageFont.truetype(base.FONT, 39), fill=IVORY, anchor="mm")
    return im


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--still", type=float)
    args = parser.parse_args()
    a = assets()
    if args.still is not None:
        render(args.still, a).save(OUT / f"v4-preview-{args.still:g}.png")
        return
    silent = OUT / "forvie-growth-comic-27s-16x9-v4-silent.mp4"
    final = OUT / "forvie-growth-comic-27s-16x9-v4.mp4"
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", str(silent)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        for n in range(FPS * DURATION):
            proc.stdin.write(render(n / FPS, a).tobytes())
        proc.stdin.close()
        error = proc.stderr.read().decode() if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(error[-2000:])
    subprocess.run(["ffmpeg", "-y", "-i", str(silent), "-stream_loop", "-1", "-i", str(OLD / "soundtrack-v4.wav"), "-t", str(DURATION), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "afade=t=out:st=25:d=2", "-movflags", "+faststart", str(final)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(final)


if __name__ == "__main__":
    main()
