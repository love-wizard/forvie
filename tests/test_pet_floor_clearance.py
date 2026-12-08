import importlib.util
from pathlib import Path

import pytest


MODULE = Path(__file__).resolve().parents[1] / "script/pet_floor_clearance.py"
spec = importlib.util.spec_from_file_location("pet_floor_clearance", MODULE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_preexisting_below_floor_vertex_is_allowed_but_new_depth_is_not():
    result = module.frame_clearance(
        baseline_z=[-0.50, -0.20], posed_z=[-0.50, -0.52],
        floor_z=-0.485, tolerance_m=0.001,
    )
    assert result["worst_vertex"] == 1
    assert result["worst_new_penetration_m"] == pytest.approx(0.034)


def test_full_mesh_gate_catches_buried_haunch_with_grounded_paws():
    result = module.frame_clearance(
        baseline_z=[-0.48, -0.30], posed_z=[-0.48, -0.66],
        floor_z=-0.485, tolerance_m=0.001,
    )
    assert result["worst_vertex"] == 1
    assert result["worst_new_penetration_m"] == pytest.approx(0.174)


def test_topology_change_cannot_be_compared_as_same_mesh():
    with pytest.raises(ValueError, match="topology"):
        module.frame_clearance([-0.48], [-0.48, -0.49], -0.485)
