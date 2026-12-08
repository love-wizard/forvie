"""Keep in-place jump poses compatible with the authored travelling leap."""

import runpy
from pathlib import Path

import pytest


RECIPE = (Path(__file__).resolve().parents[1]
          / "art/forest01/candidates/locomotion-v1/jump_recipe.py")
recipe = runpy.run_path(str(RECIPE))
in_place_jump_keys = recipe["in_place_jump_keys"]
low_arc_jump_keys = recipe["low_arc_jump_keys"]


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


def test_low_arc_changes_airborne_pitch_without_moving_contacts():
    original = (
        (1, 0.0, 0.0, 0.0, -0.39, 0.0, -0.39, 0, 0, 0),
        (8, 0.0, 0.06, 0.06, -0.27, -0.04, -0.39, -21, -5, -8),
        (11, 0.0, 0.17, 0.08, -0.12, -0.10, -0.19, -25, -3, -6),
        (16, 0.0, 0.27, 0.07, 0.02, -0.12, -0.10, -23, 0, 6),
        (20, 0.0, 0.215, 0.08, -0.055, -0.03, -0.07, 4, 2, 8),
        (36, 0.0, 0.0, 0.0, -0.39, 0.0, -0.39, 0, 0, 0),
    )

    adjusted = low_arc_jump_keys(original)

    assert adjusted[0] == original[0]
    assert adjusted[-1] == original[-1]
    assert [key[1:7] for key in adjusted] == [key[1:7] for key in original]
    assert [key[7:9] for key in adjusted[1:-1]] == [
        (-21, -5), (-6, -2), (-8, 0), (2, 1),
    ]
