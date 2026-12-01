"""Checks the USD animation block extraction before packaging mobile actions."""

import importlib.util
from pathlib import Path

import pytest


_SCRIPT = Path(__file__).resolve().parents[1] / "script/repackage-pet-action-usdz.py"
_SPEC = importlib.util.spec_from_file_location("repackage_pet_action_usdz", _SCRIPT)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)


def test_extracts_one_complete_animation_and_its_joint_order():
    usd = '''def SkelRoot "root" {
    def SkelAnimation "PetLean" {
        uniform token[] joints = ["root", "root/head"]
        float[] rotations = [1, 2]
    }
    def Skeleton "rig" {}
}'''
    block, start, end = _MODULE.animation_block(usd)
    assert usd[start:end] == block
    assert block.count("def SkelAnimation") == 1
    assert _MODULE.joint_list(block) == '["root", "root/head"]'
    assert usd[end:].startswith('\n    def Skeleton')


@pytest.mark.parametrize("usd", ["def SkelRoot \"root\" {}", 'def SkelAnimation "a" {}\ndef SkelAnimation "b" {}'])
def test_rejects_missing_or_ambiguous_animation(usd):
    with pytest.raises(ValueError, match="Expected one SkelAnimation"):
        _MODULE.animation_block(usd)


def test_rejects_unclosed_animation():
    with pytest.raises(ValueError, match="Unclosed"):
        _MODULE.animation_block('def SkelAnimation "a" {')


def test_rebinds_template_skeleton_to_candidate_animation_name():
    template = ('rel skel:animationSource = '
                '</root/rig/rig/WB_FS_v1_0_CuriousLook>\n'
                'def SkelAnimation "WB_FS_v1_0_BackPatV3" {}')
    updated = _MODULE.replace_animation_binding(
        template, "WB_FS_v1_0_CuriousLook", "WB_FS_v1_0_BackPatV3")
    assert '</root/rig/rig/WB_FS_v1_0_BackPatV3>' in updated
    assert "CuriousLook" not in updated
    with pytest.raises(ValueError, match="Expected one"):
        _MODULE.replace_animation_binding(template, "Missing", "BackPatV3")
