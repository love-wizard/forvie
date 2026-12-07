"""Keep the reviewed Listening candidate reproducible and grounded."""

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "art/forest01/candidates/expression-listen-v1"


def test_listen_direction_recipe_matches_reviewed_candidate(tmp_path):
    generated = tmp_path / "listen.json"
    subprocess.run(
        [sys.executable, str(CANDIDATE / "build_listen_direction_probe.py"),
         str(ROOT / "art/shared/quadruped-companion-motions-v3.json"),
         str(generated)],
        check=True, capture_output=True, text=True,
    )
    recipe = json.loads(generated.read_text())
    assert recipe == json.loads((CANDIDATE / "listen-direction-v7-recipe.json").read_text())

    clip = recipe["clips"][0]
    fields = clip["fields"]
    keys = {row[0]: dict(zip(fields, row[1:])) for row in clip["keys"]}
    assert clip["name"] == "ListenDirectionV7"
    assert clip["role"] == "planted_loop"
    assert keys[1] == keys[79] == dict.fromkeys(fields, 0)
    assert keys[4]["ear_l_flick"] > 0 and keys[7]["ear_l_flick"] < 0
    assert keys[4]["ear_r_flick"] > 0 and keys[7]["ear_r_flick"] < 0
    assert keys[19]["head_yaw"] == keys[55]["head_yaw"] == -12
    assert keys[19]["ear_target"] == keys[55]["ear_target"] == -20
    assert keys[19]["head_roll"] == keys[55]["head_roll"] == 0
    assert clip["review_frames"] == [1, 4, 7, 19, 55, 79]
