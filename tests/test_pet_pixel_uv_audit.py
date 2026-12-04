"""Keep the Blender review camera and pixel-to-UV diagnosis aligned."""

import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_known_greet_bow_chest_pixel_maps_to_green_atlas_face():
    result = subprocess.run(
        ["blender", "--python-exit-code", "1", "-b", "--python",
         str(ROOT / "script/audit-pet-pixel-uv.py"), "--",
         str(ROOT / "art/forest01/candidates/interaction-greet-bow-v1/greet-bow-v1.blend"),
         str(ROOT / "art/forest01/motion-profile-v1.json"),
         "--clip", "GreetBow", "--frame", "23", "--view", "front",
         "--resolution", "1024", "--camera-scale", ".55",
         "--pixel", "543,566", "--pixel", "612,560"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    line = next(line for line in result.stdout.splitlines()
                if line.startswith("PET_PIXEL_UV "))
    samples = json.loads(line.removeprefix("PET_PIXEL_UV "))["samples"]
    assert samples[0]["face"] == 935
    assert samples[1]["face"] == 9920
    assert all(sample["material"] == "WB mobile nearest-surface material"
               for sample in samples)
    assert 0 <= samples[0]["uv"][0] <= 1
    assert 0 <= samples[0]["uv"][1] <= 1
