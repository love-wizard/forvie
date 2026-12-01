"""Generate one four-view Forest Spirit mesh with Tencent's official HF Space.

Requires `conda activate xvideo` and an existing `hf auth login` session.
The downloaded mesh remains an unrigged candidate until visual inspection.
"""

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from gradio_client import Client, handle_file
from huggingface_hub import get_token


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "art/forest01/generation-inputs"
OUTPUT = ROOT / "art/forest01/candidates"
SPACE = "tencent/Hunyuan3D-2mv"


def main():
    textured = "--textured" in sys.argv
    token = get_token()
    if not token:
        raise RuntimeError("Hugging Face login is required")
    paths = {
        view: INPUT / f"forest-spirit-adult-moss-{view}-v1.png"
        for view in ("front", "back", "left", "right")
    }
    if not all(path.is_file() for path in paths.values()):
        raise FileNotFoundError("A four-view reference is missing")
    client = Client(SPACE, token=token, download_files=str(OUTPUT / "gradio-mv-cache"))
    result = client.predict(
        caption=None,
        image=None,
        mv_image_front=handle_file(str(paths["front"])),
        mv_image_back=handle_file(str(paths["back"])),
        mv_image_left=handle_file(str(paths["left"])),
        mv_image_right=handle_file(str(paths["right"])),
        steps=30,
        guidance_scale=5.0,
        seed=42,
        octree_resolution=256,
        check_box_rembg=True,
        num_chunks=8000,
        randomize_seed=False,
        api_name="/generation_all" if textured else "/shape_generation",
    )
    if textured:
        shape_file, generated_file, _preview, stats, seed = result
    else:
        generated_file, _preview, stats, seed = result
    destination = OUTPUT / (
        "hunyuan-multiview-forest-spirit-textured-v1.glb" if textured
        else "hunyuan-multiview-forest-spirit-shape-v1.glb"
    )
    downloaded = generated_file.get("path") or generated_file.get("name") or generated_file.get("value") if isinstance(generated_file, dict) else generated_file
    if not isinstance(downloaded, (str, Path)):
        raise TypeError(f"Space returned no local mesh path: {type(downloaded).__name__}")
    shutil.copyfile(downloaded, destination)
    report = {
        "space": SPACE,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs": {view: str(path.relative_to(ROOT)) for view, path in paths.items()},
        "settings": {"steps": 30, "guidance_scale": 5.0, "seed": 42,
                     "octree_resolution": 256, "check_box_rembg": True,
                     "num_chunks": 8000},
        "returned_seed": seed,
        "mesh_stats": stats,
        "output": str(destination.relative_to(ROOT)),
    }
    destination.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print("MULTIVIEW_RESULT " + json.dumps(report))


if __name__ == "__main__":
    main()
