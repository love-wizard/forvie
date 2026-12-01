"""Generate a short, gentle, loop-free companion purr without external audio assets.

Usage: python3 script/generate-pet-purr.py OUTPUT.wav
The sound is intentionally quiet; SensoryFeedback applies the final mix level.
"""

import math
import random
import sys
import wave
from pathlib import Path


RATE = 22050
DURATION = 1.55


def sample(t, noise):
    envelope = min(1.0, t / 0.10, (DURATION - t) / 0.20)
    breath = 0.62 + 0.38 * math.sin(math.pi * t / DURATION) ** 2
    pulse = 0.46 + 0.54 * max(0.0, math.sin(2 * math.pi * 23.5 * t)) ** 2
    voice = (0.50 * math.sin(2 * math.pi * 98 * t)
             + 0.22 * math.sin(2 * math.pi * 196 * t + 0.3)
             + 0.10 * math.sin(2 * math.pi * 294 * t + 0.8))
    return max(0.0, envelope) * breath * pulse * (voice + 0.025 * noise)


def generate(output):
    rng = random.Random(4107)
    count = round(RATE * DURATION)
    pcm = bytearray()
    for index in range(count):
        value = sample(index / RATE, rng.uniform(-1, 1)) * 0.64
        integer = max(-32768, min(32767, round(value * 32767)))
        pcm.extend(integer.to_bytes(2, "little", signed=True))
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(RATE)
        audio.writeframes(pcm)
    print(f"PET_PURR {output} {count} samples")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    generate(sys.argv[1])
