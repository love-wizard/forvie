"""Guard path-specific skeleton renaming used by RealityKit migration."""

import importlib.util
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "script/rename-pet-skeleton-prim.py"
SPEC = importlib.util.spec_from_file_location("rename_pet_skeleton_prim", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_renames_declaration_and_exact_binding_paths():
    source = '''def Skeleton "Rig_001" {}
rel skel:animationSource = </root/Rig_001/Idle>
rel skel:skeleton = </root/Rig_001>
def Mesh "Rig_001_accessory" {}
'''
    result = MODULE.rename_skeleton(source, "Rig_001", "Rig")
    assert 'def Skeleton "Rig"' in result
    assert "</root/Rig/Idle>" in result
    assert "</root/Rig>" in result
    assert 'def Mesh "Rig_001_accessory"' in result


@pytest.mark.parametrize("old,new", [("Rig-1", "Rig"), ("Rig", "Rig"),
                                     ("Rig", "New-Rig")])
def test_rejects_invalid_or_identical_names(old, new):
    with pytest.raises(ValueError):
        MODULE.rename_skeleton('def Skeleton "Rig" {}', old, new)


def test_rejects_existing_target_or_missing_binding():
    with pytest.raises(ValueError):
        MODULE.rename_skeleton('def Skeleton "Old" {}\ndef Skeleton "New" {}',
                               "Old", "New")
    with pytest.raises(ValueError):
        MODULE.rename_skeleton('def Skeleton "Old" {}', "Old", "New")
