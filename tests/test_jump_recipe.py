"""Keep in-place jump poses compatible with the authored travelling leap."""

import runpy
from pathlib import Path

import pytest


RECIPE = (Path(__file__).resolve().parents[1]
          / "art/forest01/candidates/locomotion-v1/jump_recipe.py")
in_place_jump_keys = runpy.run_path(str(RECIPE))["in_place_jump_keys"]


def test_in_place_jump_preserves_airborne_limb_pose_and_lands_at_origin():
    travelling = (
        (1, 0.0, 0.0, 0.0, -0.39, 0.0, -0.39, 0, 0, 0),
        (16, 0.25, 0.27, 0.32, 0.02, 0.13, -0.10, -23, 0, 6),
        (36, 0.48, 0.0, 0.48, -0.39, 0.48, -0.39, 0, 0, 0),
    )

    inplace = in_place_jump_keys(travelling)

    assert all(key[1] == 0.0 for key in inplace)
    assert all(key[3] - key[1] == pytest.approx(original[3] - original[1])
               and key[5] - key[1] == pytest.approx(original[5] - original[1])
               for key, original in zip(inplace, travelling))
    assert inplace[1][2:] == pytest.approx(
        (0.27, 0.07, 0.02, -0.12, -0.10, -23, 0, 6))
    assert inplace[-1][3] == inplace[-1][5] == 0.0
    assert travelling[-1][1] == 0.48
