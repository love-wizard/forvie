"""Keep the shipped back-pat sound reproducible and quiet enough for mixing."""

import array
import subprocess
import sys
import wave
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHIPPED = ROOT / "apps/ios/WildboundApp/Sounds/purr.wav"


def test_purr_is_reproducible_mono_pcm_with_faded_edges(tmp_path):
    generated = tmp_path / "purr.wav"
    subprocess.run([sys.executable, str(ROOT / "script/generate-pet-purr.py"),
                    str(generated)], check=True)
    assert generated.read_bytes() == SHIPPED.read_bytes()
    with wave.open(str(generated), "rb") as audio:
        assert audio.getnchannels() == 1
        assert audio.getsampwidth() == 2
        assert audio.getframerate() == 22050
        assert 1.5 < audio.getnframes() / audio.getframerate() < 1.6
        samples = array.array("h", audio.readframes(audio.getnframes()))
    assert max(abs(value) for value in samples) < 30000
    assert max(abs(value) for value in samples[:100]) < 1000
    assert max(abs(value) for value in samples[-100:]) < 1000
