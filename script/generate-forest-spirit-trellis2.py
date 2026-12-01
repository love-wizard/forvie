"""Generate one textured Forest Spirit candidate via Microsoft's official Space.

Requires `conda activate xvideo` and an existing Hugging Face login.
The output is an unrigged candidate; visual and topology review is mandatory.
"""

import json
import shutil
import struct
import time
from datetime import datetime, timezone
from pathlib import Path

from gradio_client import Client, handle_file
from huggingface_hub import get_token
import httpx


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "art/forest01/generation-inputs/forest-spirit-adult-moss-three-quarter-v1.png"
OUTPUT = ROOT / "art/forest01/candidates/trellis2-forest-spirit-v1.glb"
CACHE = OUTPUT.parent / "gradio-trellis-cache"


def local_path(value):
    if isinstance(value, dict):
        value = value.get("path") or value.get("name") or value.get("value")
    if not isinstance(value, (str, Path)):
        raise TypeError("Space returned no local GLB path")
    return value


def complete_glb(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size < 20:
        return False
    with path.open("rb") as stream:
        header = stream.read(12)
    return header[:4] == b"glTF" and struct.unpack_from("<I", header, 8)[0] == path.stat().st_size


def main():
    token = get_token()
    if not token:
        raise RuntimeError("Hugging Face login is required")
    started_at = time.time()
    client = Client("microsoft/TRELLIS.2", token=token, download_files=str(CACHE))
    client.predict(api_name="/start_session")
    print("TRELLIS2_SESSION_STARTED", flush=True)
    # The input already has an alpha-masked foreground.
    preview = client.predict(
        image=handle_file(str(INPUT)), seed=42, resolution="1024",
        ss_guidance_strength=7.5, ss_guidance_rescale=0.7,
        ss_sampling_steps=12, ss_rescale_t=5.0,
        shape_slat_guidance_strength=7.5,
        shape_slat_guidance_rescale=0.5,
        shape_slat_sampling_steps=12, shape_slat_rescale_t=3.0,
        tex_slat_guidance_strength=1.0,
        tex_slat_guidance_rescale=0.0,
        tex_slat_sampling_steps=12, tex_slat_rescale_t=3.0,
        api_name="/image_to_3d",
    )
    print("TRELLIS2_PREVIEW_READY", bool(preview), flush=True)
    try:
        _model, downloadable = client.predict(
            decimation_target=300000, texture_size=2048, api_name="/extract_glb"
        )
        downloaded = Path(local_path(downloadable))
    except httpx.ReadTimeout:
        # Gradio downloads two copies of the same GLB and may time out on the
        # second. Only accept a complete file created by this session.
        matches = [path for path in CACHE.glob("*/*.glb")
                   if path.stat().st_mtime >= started_at and complete_glb(path)]
        if not matches:
            raise
        downloaded = max(matches, key=lambda path: path.stat().st_mtime)
    if not complete_glb(downloaded):
        raise ValueError("Downloaded GLB is incomplete")
    shutil.copyfile(downloaded, OUTPUT)
    report = {
        "space": "microsoft/TRELLIS.2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input": str(INPUT.relative_to(ROOT)),
        "seed": 42,
        "resolution": 1024,
        "decimation_target": 300000,
        "texture_size": 2048,
        "output": str(OUTPUT.relative_to(ROOT)),
    }
    OUTPUT.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print("TRELLIS2_RESULT " + json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
