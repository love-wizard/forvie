"""Add timed English narration and captions to the no-jump Forvie cut."""

from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import build_forvie_promo as base
import build_forvie_promo_v4 as visual


OUT = Path(__file__).resolve().parents[1] / "artifacts/forvie-promo-v1"
VOICE = OUT / "voice-v5"
VOICE_SUFFIX = "-edge"
FPS = visual.FPS
LINES = [
    ("01", 0.15, "YOUR LIFE SETS ANOTHER IN MOTION"),
    ("02", 2.85, "EVERY HEARTBEAT. EVERY STEP."),
    ("03", 6.25, "MEET FORVIE"),
    ("04", 9.3, "TOGETHER, YOU GO FURTHER"),
    ("05", 14.65, "AND TOGETHER, YOU GROW"),
    ("06", 18.95, "SIDE BY SIDE, WHEREVER THE TRAIL LEADS"),
    ("07", 23.15, ""),
]
DURATIONS = {"01": 2.44, "02": 3.26, "03": 1.74, "04": 2.18, "05": 2.1, "06": 3.14, "07": 3.64}


def caption_frame(t: float, art: dict[str, Image.Image]) -> Image.Image:
    im = visual.render(t, art)
    for key, start, line in LINES:
        if not line or t < start - .12 or t > start + DURATIONS[key] + .2:
            continue
        fade_in = min(1, (t - start + .12) / .24)
        fade_out = min(1, (start + DURATIONS[key] + .2 - t) / .24)
        alpha = round(255 * max(0, min(fade_in, fade_out)))
        if not alpha:
            continue
        overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        font = ImageFont.truetype(base.FONT, 26 if len(line) > 35 else 29)
        bounds = d.textbbox((0, 0), line, font=font)
        width = bounds[2] - bounds[0] + 60
        x = (visual.W - width) // 2
        d.rounded_rectangle((x, 605, x + width, 666), radius=5, fill=(7, 20, 28, round(alpha * .84)))
        d.text((visual.W // 2, 634), line, font=font, fill=(244, 232, 209, alpha), anchor="mm")
        im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
        break
    return im


def main(version: str = "v5") -> None:
    art = visual.assets()
    duration = visual.DURATION
    silent = OUT / f"forvie-growth-comic-{duration}s-16x9-{version}-silent.mp4"
    final = OUT / f"forvie-growth-comic-{duration}s-16x9-{version}-voice.mp4"
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", str(silent)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        for n in range(FPS * duration):
            proc.stdin.write(caption_frame(n / FPS, art).tobytes())
        proc.stdin.close()
        error = proc.stderr.read().decode() if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(error[-2000:])
    inputs = ["-i", str(silent), "-stream_loop", "-1", "-i", str(visual.OLD / "soundtrack-v4.wav")]
    for key, _, _ in LINES:
        inputs += ["-i", str(VOICE / f"{key}{VOICE_SUFFIX}.mp3")]
    filters = [f"[1:a]volume=0.8,atrim=0:{duration},afade=t=out:st={duration-2}:d=2[music]"]
    labels = []
    for index, (_, start, _) in enumerate(LINES, 2):
        name = f"v{index}"
        filters.append(f"[{index}:a]atempo=1.2,adelay={round(start * 1000)},volume=0.9[{name}]")
        labels.append(f"[{name}]")
    filters.append("".join(labels) + f"amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0[voice]")
    filters.append("[music][voice]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[a]")
    subprocess.run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(duration), "-movflags", "+faststart", str(final)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(final)


if __name__ == "__main__":
    main()
