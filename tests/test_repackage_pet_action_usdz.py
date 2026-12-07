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


def test_repackaging_uses_candidate_frame_range_and_rate():
    source = '''#usda 1.0
(
    startTimeCode = 1
    endTimeCode = 25
    framesPerSecond = 30
    timeCodesPerSecond = 30
)
def SkelRoot "source" {}
'''
    shell = '''#usda 1.0
(
    startTimeCode = 1
    endTimeCode = 61
    framesPerSecond = 24
    timeCodesPerSecond = 24
)
def SkelRoot "shell" {}
'''
    result = _MODULE.copy_stage_timing(source, shell)
    assert "endTimeCode = 25" in result
    assert "framesPerSecond = 30" in result
    assert "timeCodesPerSecond = 30" in result
    assert 'def SkelRoot "shell"' in result
    assert "endTimeCode = 61" not in result


def test_repackaging_rejects_missing_timing_metadata():
    stage = '#usda 1.0\n(\n    startTimeCode = 1\n)\n'
    with pytest.raises(ValueError, match="endTimeCode missing"):
        _MODULE.copy_stage_timing(stage, stage)


def test_repackaging_uses_candidate_skeleton_rest_pose():
    source = 'def Skeleton "rig" {\n    uniform matrix4d[] restTransforms = [( (1, 0) )]\n}'
    shell = 'def Skeleton "rig" {\n        uniform matrix4d[] restTransforms = [( (0, 1) )]\n}'
    result = _MODULE.copy_skeleton_rest(source, shell)
    assert '        uniform matrix4d[] restTransforms = [( (1, 0) )]' in result
    assert '( (0, 1) )' not in result


def test_repackaging_rejects_missing_skeleton_rest_pose():
    with pytest.raises(ValueError, match="one source and one template"):
        _MODULE.copy_skeleton_rest('def Skeleton "rig" {}', 'def Skeleton "rig" {}')
