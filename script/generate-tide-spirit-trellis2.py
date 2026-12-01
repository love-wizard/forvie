"""Generate Tide 02 with the same TRELLIS.2 settings used for Forest 01.

Run in ``conda activate xvideo``. On this machine, bypass the configured proxy
for the Space only: ``no_proxy=microsoft-trellis-2.hf.space`` and ``NO_PROXY``.
Gradio's automatic download can time out after a completed generation, so this
script retrieves the returned file URL and downloads the GLB separately.
The result is an unrigged shape candidate, not a shippable pet.
"""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from gradio_client import Client, handle_file
from huggingface_hub import get_token


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "art/tide02/generation-inputs/tide-spirit-three-quarter-rgba-1024-v1.png"
OUTPUT = ROOT / "art/tide02/candidates/trellis2-tide-spirit-v1.glb"
SPACE = "microsoft/TRELLIS.2"
BASE_URL = "https://microsoft-trellis-2.hf.space/"


def complete_glb(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < 20:
        return False
    with path.open("rb") as stream:
        header = stream.read(12)
    return (header[:4] == b"glTF" and
            int.from_bytes(header[8:12], "little") == path.stat().st_size)


def file_url(value) -> str:
    """Get a Gradio file URL without guessing a local cache path."""
    if isinstance(value, dict):
        value = value.get("url") or value.get("path") or value.get("name")
    if not isinstance(value, str) or not value:
        raise TypeError("Space returned no downloadable GLB URL")
    if value.startswith("http://") or value.startswith("https://"):
        return value
    if value.startswith("/gradio_api/"):
        return urljoin(BASE_URL, value)
    if value.startswith("/tmp/"):
        return urljoin(BASE_URL, "gradio_api/file=" + value)
    raise ValueError(f"Unsupported Gradio file location: {value[:80]}")


def download_glb(url: str, path: Path) -> None:
    partial = path.with_suffix(".glb.part")
    for attempt in range(1, 4):
        command = [
            "curl", "--fail", "--location", "--silent", "--show-error",
            "--noproxy", "microsoft-trellis-2.hf.space",
            "--connect-timeout", "30", "--max-time", "600", "--continue-at", "-",
            "--output", str(partial), url,
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0 and complete_glb(partial):
            partial.replace(path)
            return
        print(f"TRELLIS2_DOWNLOAD_RETRY {attempt} {result.stderr[-200:]}", flush=True)
        time.sleep(3)
    raise RuntimeError("GLB download did not pass header and byte-length validation")


def main() -> None:
    token = get_token()
    if not token:
        raise RuntimeError("Hugging Face login is required")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    client = Client(SPACE, token=token, download_files=False)
    client.predict(api_name="/start_session")
    print("TRELLIS2_SESSION_STARTED", flush=True)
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
    model, downloadable = client.predict(
        decimation_target=300000, texture_size=2048, api_name="/extract_glb"
    )
    url = file_url(downloadable)
    print("TRELLIS2_FILE_READY", flush=True)
    download_glb(url, OUTPUT)
    report = {
        "space": SPACE,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input": str(INPUT.relative_to(ROOT)),
        "seed": 42,
        "resolution": 1024,
        "decimation_target": 300000,
        "texture_size": 2048,
        "output": str(OUTPUT.relative_to(ROOT)),
        "bytes": OUTPUT.stat().st_size,
        "model_result_type": type(model).__name__,
    }
    OUTPUT.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print("TRELLIS2_RESULT " + json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
