"""Translation channels must move a rig in world intent and close cleanly."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "art/forest01/candidates/locomotion-v1/forest-spirit-v10-chestfix.blend"
PROFILE = ROOT / "art/forest01/motion-profile-v1.json"
RECIPE = ROOT / "art/forest01/candidates/expression-startle-v1/startle-recoil-v3.json"
COMPILER = ROOT / "script/compile-pet-motions.py"


def compile_recipe(blender, recipe, output):
    return subprocess.run(
        [blender, "-b", "--python-exit-code", "1", "--python", str(COMPILER),
         "--", str(SOURCE), str(PROFILE), str(recipe), str(output)],
        capture_output=True, text=True, timeout=60,
    )


def test_world_space_recoil_translation_compiles_and_recovers(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "startle.blend"
    result = compile_recipe(blender, RECIPE, output)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(output.with_suffix(".json").read_text())
    clip = report["clips"]["Startle"]
    assert clip["frames"] == [1, 37]
    assert clip["max_translation_m"]["root"] > 0.07
    assert clip["max_vertex_displacement_m"] > 0.08
    assert clip["loop_translation_error_m"] == 0
    assert clip["samples"]["7"]["vertices_below_ground_allowance"] == 0
    assert "root" in clip["touched_bones"]


def test_planted_loop_rejects_unclosed_translation(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    recipe = json.loads(RECIPE.read_text())
    clip = recipe["clips"][0]
    clip["role"] = "planted_loop"
    clip["keys"][-1][clip["fields"].index("root_back") + 1] = -0.02
    modified = tmp_path / "unclosed.json"
    modified.write_text(json.dumps(recipe))
    result = compile_recipe(blender, modified, tmp_path / "unclosed.blend")
    assert result.returncode != 0
    assert "AssertionError" in result.stdout + result.stderr
