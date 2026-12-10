"""Both sound directions must return to the same neutral pose."""

import importlib.util
import json
from pathlib import Path
import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "art/forest01/candidates/expression-listen-v1"
SCRIPT = CANDIDATE / "build_listen_bidirectional.py"
spec = importlib.util.spec_from_file_location("listen_bidirectional", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_mirrored_listening_targets_opposite_sound_direction():
    source = json.loads((CANDIDATE / "listen-direction-v7-recipe.json").read_text())
    result = module.build(source)
    assert result == json.loads((CANDIDATE / "listen-bidirectional-v1-recipe.json").read_text())
    left, right = result["clips"]
    assert source["clips"][0]["name"] == "ListenDirectionV7"
    assert [left["name"], right["name"]] == [
        "ListenDirectionLeftV1", "ListenDirectionRightV1"
    ]
    for l, r in zip(left["keys"], right["keys"]):
        assert l[0] == r[0]
        lp = dict(zip(left["fields"], l[1:]))
        rp = dict(zip(right["fields"], r[1:]))
        assert rp["head_yaw"] == -lp["head_yaw"]
        assert rp["neck_yaw"] == -lp["neck_yaw"]
        assert rp["ear_target"] == -lp["ear_target"]
        assert rp["ear_r_flick_mirror"] == lp["ear_l_flick"]
        assert rp["ear_l_flick_mirror"] == lp["ear_r_flick"]
    assert left["keys"][0][1:] == right["keys"][0][1:]
    assert left["keys"][-1][1:] == right["keys"][-1][1:]
    assert result["channels"]["ear_r_flick_mirror"] == [
        ["ear_r_base", "x", -1], ["ear_r_tip", "x", 0.6]
    ]


def test_mirror_rejects_non_ear_channel():
    with pytest.raises(ValueError, match="non-ear X channel"):
        module.mirror_channel([["head", "z", 1]], "l", "r")
