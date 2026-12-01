"""Guard the selected visual source and keep rejected LODs out of delivery."""

import json
import re
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "art/forest01/candidates"


def test_selected_source_is_complete_and_unrigged():
    source = CANDIDATES / "trellis2-forest-spirit-v1.glb"
    with source.open("rb") as stream:
        header = stream.read(12)
    assert header[:4] == b"glTF"
    assert struct.unpack_from("<I", header, 8)[0] == source.stat().st_size
    audit = json.loads((CANDIDATES / "trellis2-forest-spirit-v1-audit.json").read_text())
    assert audit["triangles"] == 289_312
    assert audit["materials"] == 1
    assert audit["bones"] == audit["shape_keys"] == audit["actions"] == 0
    welded = json.loads((CANDIDATES / "trellis2-forest-spirit-v1-welded-audit.json").read_text())
    assert welded["components_after_weld"] == 38
    assert welded["largest_components"][0] > 0.98 * welded["vertices_after_weld"]


def test_source_blend_can_be_rebuilt_with_packed_images(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "trellis-source.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "prepare_trellis_source.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-v1.glb"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["triangles"] == 289_312
    assert report["uv_layers"] == report["materials"] == 1
    assert len(report["packed_images"]) == 2
    assert report["status"] == "authoring_source_unrigged"
    assert target.stat().st_size > 0


def test_direct_mobile_decimation_is_rejected():
    medium = json.loads((CANDIDATES / "trellis2-forest-spirit-lod-probe-v1.json").read_text())
    mobile = json.loads((CANDIDATES / "trellis2-forest-spirit-lod-probe-v2.json").read_text())
    assert medium["result_triangles"] == 72_328
    assert mobile["result_triangles"] == 14_464
    assert medium["status"] == mobile["status"] == "visual_probe_only"


def test_continuous_mesh_is_closed_but_material_transfer_is_only_a_probe():
    continuous = json.loads((CANDIDATES / "trellis2-forest-spirit-continuous-lod-v1.json").read_text())
    transfer = json.loads((CANDIDATES / "trellis2-forest-spirit-uv-transfer-v1.json").read_text())
    assert continuous["triangles"] == 15_000
    assert continuous["nonmanifold_edges"] == 0
    assert continuous["source_preserved"]
    assert transfer["triangles"] == 15_000
    assert transfer["uv_layers"] == transfer["materials"] == 1
    assert continuous["status"] == transfer["status"] == "visual_probe_only"


def test_rig_probe_can_be_rebuilt_but_is_not_animation_accepted(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "rig-probe.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "rig_trellis_lod_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-uv-transfer-v1.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["triangles"] == 15_000
    assert report["bones"] == 31
    assert report["weighted_vertices"] == report["vertices"] == 7_386
    assert report["unweighted_vertices"] == 0
    assert report["weight_method"] == "coordinate_probe"
    assert report["status"] == "deformation_probe_only"
    assert target.stat().st_size > 0


def test_cleaning_floaters_unlocks_blender_heat_skinning(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    clean = json.loads((CANDIDATES / "trellis2-forest-spirit-skin-clean-v1.json").read_text())
    assert clean["components_before"] == 22
    assert clean["vertices_removed"] == 63
    assert clean["vertices"] == 7_323
    target = tmp_path / "heat-skin.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "rig_trellis_lod_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-skin-clean-v1.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["weight_method"] == "blender_bone_heat"
    assert report["weighted_vertices"] == report["vertices"] == 7_323
    assert report["unweighted_vertices"] == 0


def test_hero_skin_and_idle_export_keep_character_controls():
    skin = json.loads((CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.json").read_text())
    idle = json.loads((CANDIDATES / "trellis2-forest-spirit-hero-idle-v3-audit.json").read_text())
    assert skin["triangles"] == 72_328
    assert skin["bones"] == 31
    assert skin["weighted_vertices"] == skin["vertices"]
    assert skin["maximum_influences"] <= 4
    assert idle["triangles"] == 72_328
    assert idle["bones"] == 31
    assert idle["shape_keys"] == 1
    assert idle["actions"] == 2


def test_eight_second_hero_idle_loops_without_paw_sliding(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "idle-v4.blend"
    glb = tmp_path / "idle-v4.glb"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "animate_trellis_hero_idle_v4.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"),
         str(target), str(glb)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["frames"] == [1, 241] and report["fps"] == 30
    assert report["triangles"] == 72_328 and report["bones"] == 31
    assert "Breathe" in report["shape_keys"] and len(report["actions"]) == 2
    assert report["loop_rotation_error_degrees"] < 0.01
    assert report["loop_breath_error"] < 1e-6
    assert report["loop_paw_error_m"] < 1e-6
    assert report["head_motion_degrees_at_frame_67"] > 3
    assert report["status"] == "idle_review_only"


def test_priority_decimation_probe_stays_out_of_mobile_delivery(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "priority-lod.blend"
    glb = tmp_path / "priority-lod.glb"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "decimate_trellis_priority_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-v1.glb"), str(target), str(glb)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_triangles"] == 289_312
    assert report["result_triangles"] > 15_000
    assert report["uv_layers"] == report["materials"] == 1
    assert report["status"] == "visual_probe_only"


def test_hero_weight_transfer_is_reproducible(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "hero-skin.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "transfer_clean_skin_to_hero.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-skin-clean-rig-v1.blend"),
         str(CANDIDATES / "trellis2-forest-spirit-lod-probe-v1.glb"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["weighted_vertices"] == report["vertices"]
    assert report["maximum_influences"] == 4
    assert report["bones"] == 31
    assert report["materials"] == 1


def test_visual_hero_coincident_seams_have_consistent_skin_weights(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "seam-weights.json"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "audit_trellis_seam_weights.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.read_text())
    assert report["vertices"] == 85_101
    assert report["coincident_groups"] > 8_000
    assert report["mismatched_groups"] == report["mismatched_vertices"] == 0


def test_usdz_contains_png_materials_and_skeleton():
    package = CANDIDATES / "trellis2-forest-spirit-hero-idle-v7.usdz"
    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        assert len(names) == 3
        assert any(name.endswith(".usdc") for name in names)
        assert sum(name.endswith(".png") for name in names) == 2
        assert not any(name.endswith(".webp") for name in names)
    report = json.loads(package.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert "Breathe" in report["shape_keys"]
    checker = shutil.which("usdchecker")
    if checker:
        result = subprocess.run([checker, "--arkit", str(package)],
                                capture_output=True, text=True, timeout=30)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "Success!" in result.stdout


def test_hop_probe_keeps_all_four_feet_planted_in_contact_phases(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "hop-probe.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_trellis_hop_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-foot-ik-v5.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["frames"] == [1, 61]
    assert report["fps"] == 30
    assert set(report["contact_error_max_by_frame"]) == {"1", "9", "15", "42", "49", "61"}
    assert max(report["contact_error_max_by_frame"].values()) < 0.001
    assert report["apex_world_z"] - report["root_world_z"]["1"] == pytest.approx(0.22, abs=1e-4)
    assert report["status"] == "motion_probe_only"


def test_ankle_ik_hop_keeps_paws_level_and_contacts_planted(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    ankle = tmp_path / "ankle.blend"
    hop = tmp_path / "ankle-hop.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "add_trellis_ankle_ik_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"), str(ankle)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    setup = json.loads(ankle.with_suffix(".json").read_text())
    assert set(setup["feet"]) == {"front_l", "front_r", "hind_l", "hind_r"}
    assert setup["measurements"]["2"]["root_world_z"] - setup["measurements"]["1"]["root_world_z"] == pytest.approx(-0.10, abs=1e-4)
    assert max(setup["measurements"]["2"]["toe_errors"].values()) < 0.001
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_trellis_ankle_hop_probe.py"),
         "--", str(ankle), str(hop)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(hop.with_suffix(".json").read_text())
    assert report["frames"] == [1, 61] and report["fps"] == 30
    assert report["root_world_z"]["27"] - report["root_world_z"]["1"] == pytest.approx(0.22, abs=1e-4)
    for frame in ("1", "9", "15", "42", "49", "61"):
        assert max(foot["ankle_error"] for foot in report["feet"][frame].values()) < 0.001
        assert max(foot["toe_error"] for foot in report["feet"][frame].values()) < 0.001
    for name, foot in report["feet"]["27"].items():
        assert foot["toe_world_z"] - report["feet"]["1"][name]["toe_world_z"] == pytest.approx(0.30, abs=1e-3)
    assert report["status"] == "motion_probe_only"


def test_local_weight_smoothing_and_small_turn_hop_are_reproducible(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    smooth = tmp_path / "smooth.blend"
    ankle = tmp_path / "ankle.blend"
    hop = tmp_path / "small-hop.blend"
    turn = tmp_path / "turn.blend"
    commands = (
        ("smooth_trellis_local_weights_probe.py",
         CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend", smooth, "5"),
        ("add_trellis_ankle_ik_probe.py", smooth, ankle),
        ("build_trellis_ankle_hop_probe.py", ankle, hop, "--small"),
        ("build_trellis_turn_hop_probe.py", hop, turn, "--inertia"),
    )
    for script, *args in commands:
        subprocess.run(
            [blender, "-b", "--python", str(CANDIDATES / script),
             "--", *map(str, args)],
            check=True, capture_output=True, text=True, timeout=120,
        )
    smooth_report = json.loads(smooth.with_suffix(".json").read_text())
    assert smooth_report["smoothing_repeats"] == 5
    assert smooth_report["changed_inside"] > 40_000
    assert smooth_report["changed_outside"] == 0
    assert smooth_report["maximum_influences"] <= 4
    hop_report = json.loads(hop.with_suffix(".json").read_text())
    assert hop_report["small_hop"] is True
    assert hop_report["root_world_z"]["27"] - hop_report["root_world_z"]["1"] == pytest.approx(0.12, abs=1e-4)
    assert hop_report["apex_foot_lift"] == pytest.approx(0.15)
    turn_report = json.loads(turn.with_suffix(".json").read_text())
    assert turn_report["turn_degrees"] == 180
    assert turn_report["inertia"] is True
    for frame in ("1", "9", "15", "42", "49", "61"):
        assert max(foot["ankle_error"] for foot in turn_report["contact_frames"][frame].values()) < 0.001
        assert max(abs(foot["toe_world_z"] + 0.48)
                   for foot in turn_report["contact_frames"][frame].values()) < 0.001


def test_turn_hop_renderer_produces_back_and_front_review_frames(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "render_trellis_turn_hop.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-turn-hop-v2-inertia.blend"),
         str(tmp_path), "1,49"],
        check=True, capture_output=True, text=True, timeout=120,
    )
    for frame in (1, 49):
        assert (tmp_path / f"frame-{frame:03d}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    reaction_frames = tmp_path / "reaction"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "render_trellis_turn_hop.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-reactions-v1.blend"),
         str(reaction_frames), "23,91", "WB_FS_v1.0_PetLean"],
        check=True, capture_output=True, text=True, timeout=120,
    )
    assert (reaction_frames / "frame-023.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_paw_weight_cleanup_removes_cross_limb_hop_tearing(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    cleaned = tmp_path / "paw-clean.blend"
    audit = tmp_path / "paw-deformation.json"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "clean_trellis_paw_weights_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-turn-hop-v2-inertia.blend"), str(cleaned)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(cleaned.with_suffix(".json").read_text())
    assert report["status"] == "paw_weight_probe_only"
    assert report["max_influences"] <= 4
    assert report["changed_vertices_by_limb"]["hind_l"] > 2_000
    assert report["changed_vertices_by_limb"]["hind_r"] > 2_000
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "audit_trellis_hop_deformation.py"),
         "--", str(cleaned), str(audit)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    new_frame = json.loads(audit.read_text())["frames"]["27"]["stretched_edges_by_region"]
    prior_frame = json.loads((CANDIDATES / "trellis2-forest-spirit-ankle-hop-v4-small-deformation.json").read_text())["frames"]["27"]["stretched_edges_by_region"]
    assert new_frame["hindquarter"] < prior_frame["hindquarter"] * 0.6
    assert new_frame["shoulder_chest"] <= prior_frame["shoulder_chest"] * 1.1


def test_reaction_clips_reuse_the_skinned_pet_and_keep_paws_planted(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "reactions.blend"
    glb = tmp_path / "reactions.glb"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "animate_trellis_reactions.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-idle-v5-pawclean.blend"),
         str(target), str(glb)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert report["status"] == "reaction_review_only"
    assert set(report["clips"]) == {"PetLean", "Nod", "HeadShake", "TailWag"}
    for clip in report["clips"].values():
        assert clip["head_loop_error_degrees"] < 0.001
        assert clip["tail_loop_error_degrees"] < 0.001
        assert clip["paw_loop_drift_m"] < 0.001
    with glb.open("rb") as stream:
        header = stream.read(20)
        json_length = struct.unpack_from("<I", header, 12)[0]
        exported = json.loads(stream.read(json_length))
    assert len(exported["skins"]) == 1
    assert len(exported["meshes"]) == 1
    assert {entry["name"] for entry in exported["animations"]} >= {
        "WB_FS_v1.0_HeroIdle_8s_review", "WB_FS_v1.0_PetLean",
        "WB_FS_v1.0_Nod", "WB_FS_v1.0_HeadShake", "WB_FS_v1.0_TailWag",
    }


def test_petlean_usdz_reuses_hero_skeleton_without_duplicate_mesh(tmp_path):
    blender = shutil.which("blender")
    usdcat = shutil.which("usdcat")
    if not blender or not usdcat or not shutil.which("usdzip"):
        pytest.skip("Blender and USD command-line tools are required")
    target = tmp_path / "petlean.usdz"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "export_trellis_hero_usdz_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-reactions-v1.blend"),
         str(target), "WB_FS_v1.0_PetLean", "--animation-only"],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["animation_only"] is True
    assert report["binding_proxy"] is True
    assert report["bones"] == 31
    assert target.stat().st_size < 100_000

    hero = subprocess.check_output(
        [usdcat, str(CANDIDATES / "trellis2-forest-spirit-hero-idle-v8-pawclean.usdz")],
        text=True,
    )
    reaction = subprocess.check_output([usdcat, str(target)], text=True)
    shipped = subprocess.check_output(
        [usdcat, str(ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritPetLean.usdz")],
        text=True,
    )
    # USD sibling prim order is not stable across Blender exports. Compare the
    # binding proxy and the rest of the stage separately, preserving animation
    # samples and skeleton values rather than requiring identical text order.
    def separate_proxy(stage):
        start = stage.index('    def Xform "WB_FS_AnimationBindingProxy"')
        end = stage.index('\n    }\n', start) + len('\n    }\n')
        proxy = stage[start:end]
        rest = stage[:start] + stage[end:]
        return ([line.strip() for line in proxy.splitlines() if line.strip()],
                [line.strip() for line in rest.splitlines() if line.strip()])

    # Content Lean v2 replaces the old PetLean animation samples while keeping
    # its animation-only binding shell. The approved v2 package is the app clip.
    approved = (CANDIDATES / "expression-content-v1/content-lean-v2.usdz")
    assert (ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritPetLean.usdz").read_bytes() == approved.read_bytes()
    assert separate_proxy(reaction)[0] == separate_proxy(shipped)[0]
    assert shipped.count('def SkelAnimation "WB_FS_v1_0_PetLean"') == 1
    assert shipped.count('def Mesh "WB_FS_AnimationBindingProxyMesh"') == 1
    joints = r"uniform token\[\] joints = (\[[^\n]+\])"
    assert re.search(joints, hero).group(1) == re.search(joints, reaction).group(1)
    assert 'def SkelAnimation "WB_FS_v1_0_PetLean"' in reaction
    assert 'def Mesh "WB_FS_AnimationBindingProxyMesh"' in reaction
    if checker := shutil.which("usdchecker"):
        check = subprocess.run([checker, "--arkit", str(target)], capture_output=True, text=True)
        assert check.returncode == 0, check.stdout + check.stderr
        shipped_check = subprocess.run(
            [checker, "--arkit", str(approved)], capture_output=True, text=True)
        assert shipped_check.returncode == 0, shipped_check.stdout + shipped_check.stderr


def test_lift_clips_bend_paws_and_share_the_phone_skeleton(tmp_path):
    blender = shutil.which("blender")
    usdcat = shutil.which("usdcat")
    if not blender or not usdcat:
        pytest.skip("Blender and USD command-line tools are required")
    target = tmp_path / "lift.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "animate_trellis_lift.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-reactions-v1.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert set(report["clips"]) == {"LiftIn", "LiftOut"}
    for clip in report["clips"].values():
        assert clip["frames"] == [1, 31]
        assert clip["front_lower_change_degrees"] > 20
        assert clip["hind_upper_change_degrees"] > 20
        assert clip["tail_change_degrees"] > 8

    hero = subprocess.check_output(
        [usdcat, str(CANDIDATES / "trellis2-forest-spirit-hero-idle-v8-pawclean.usdz")],
        text=True,
    )
    joints = r"uniform token\[\] joints = (\[[^\n]+\])"
    for name, resource in (("LiftIn", "ForestSpiritLiftIn"),
                           ("LiftOut", "ForestSpiritLiftOut")):
        shipped = ROOT / f"apps/ios/WildboundApp/Assets/{resource}.usdz"
        assert shipped.stat().st_size < 100_000
        animation = subprocess.check_output([usdcat, str(shipped)], text=True)
        assert re.search(joints, hero).group(1) == re.search(joints, animation).group(1)
        assert f'def SkelAnimation "WB_FS_v1_0_{name}"' in animation
        assert 'def Mesh "WB_FS_AnimationBindingProxyMesh"' in animation
        if checker := shutil.which("usdchecker"):
            check = subprocess.run([checker, "--arkit", str(shipped)], capture_output=True, text=True)
            assert check.returncode == 0, check.stdout + check.stderr


def test_tail_wag_clip_reuses_the_phone_skeleton(tmp_path):
    usdcat = shutil.which("usdcat")
    if not usdcat:
        pytest.skip("USD command-line tools are required")
    report = json.loads((CANDIDATES / "trellis2-forest-spirit-reactions-v1.json").read_text())
    assert report["clips"]["TailWag"]["tail_mid_degrees"] > 5
    shipped = ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritTailWag.usdz"
    assert shipped.stat().st_size < 100_000
    hero = subprocess.check_output(
        [usdcat, str(CANDIDATES / "trellis2-forest-spirit-hero-idle-v8-pawclean.usdz")],
        text=True,
    )
    animation = subprocess.check_output([usdcat, str(shipped)], text=True)
    joints = r"uniform token\[\] joints = (\[[^\n]+\])"
    assert re.search(joints, hero).group(1) == re.search(joints, animation).group(1)
    assert 'def SkelAnimation "WB_FS_v1_0_TailWag"' in animation
    assert 'def Mesh "WB_FS_AnimationBindingProxyMesh"' in animation
    if checker := shutil.which("usdchecker"):
        check = subprocess.run([checker, "--arkit", str(shipped)], capture_output=True, text=True)
        assert check.returncode == 0, check.stdout + check.stderr


def test_rest_probe_shows_contact_gap_and_stays_out_of_phone(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "rest-probe.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "animate_trellis_sleep_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-reactions-v1.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert set(report["clips"]) == {"RestIn", "RestBreath", "RestOut"}
    rest = report["clips"]["RestIn"]
    stand = report["clips"]["RestOut"]
    assert rest["root_drop_m"] == pytest.approx(0.25)
    assert rest["root_roll_degrees"] == pytest.approx(70)
    assert rest["mesh_vertices_near_ground"] < stand["mesh_vertices_near_ground"]
    assert report["status"] == "visual_probe_only"
    assert not (ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritSleep.usdz").exists()


def test_foot_ik_crouch_keeps_anchors_within_one_millimeter(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "foot-ik.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "add_trellis_foot_ik_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert len(report["foot_targets"]) == 4
    assert max(error for frame in report["contact_error"].values()
               for error in frame.values()) < 0.001
    assert report["root_world_z"]["2"] - report["root_world_z"]["1"] == pytest.approx(-0.10, abs=1e-4)
    assert report["status"] == "visual_probe_only"


def test_eye_shape_probe_is_real_geometry_but_not_accepted(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "eye-probe.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "add_trellis_blink_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-idle-v3.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["shape_key"] == "Blink"
    assert report["affected_vertices"] > 0
    assert report["maximum_shift"] > 0
    assert report["status"] == "visual_probe_only"


def test_eye_retopology_preparation_preserves_hero_and_marks_both_sockets(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "eye-retopology.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "prepare_trellis_eye_retopology.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_faces_unchanged"] == 72_328
    assert set(report["sides"]) == {"outer", "frontal"}
    assert report["sides"]["outer"]["normal"] == [0, -1, 0]
    assert report["sides"]["frontal"]["normal"] == [1, 0, 0]
    for side in report["sides"].values():
        assert side["patch_faces"] > 1_000
        assert all(ring["points"] == 64 and ring["misses"] == 0
                   for ring in side["rings"].values())
    assert all(ring["bounds"][1][1] < -0.07
               for ring in report["sides"]["outer"]["rings"].values())
    assert all(ring["bounds"][0][0] > 0.33
               for ring in report["sides"]["frontal"]["rings"].values())
    assert report["status"] == "modeling_preparation_only"


def test_conformal_blink_candidate_has_real_lids_but_is_not_shipped(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "blink-candidate.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_trellis_blink_candidate.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_faces_unchanged"] == 72_328
    assert set(report["lids"]) == {
        "outer_upper", "outer_lower", "frontal_upper", "frontal_lower"
    }
    assert all(lid["shape_key"] == "Blink" and lid["vertices"] > 500
               for lid in report["lids"].values())
    assert report["status"] == "visual_candidate_only"
    assert not (ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritBlink.usdz").exists()


def test_rebuilt_lid_probe_keeps_original_eye_and_has_two_closing_lids_per_side(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "face-overlay.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "rebuild_face_candidate.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"),
         str(target), "--overlay"],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["overlay_original_eyes"] is True
    assert report["paint_cover_vertices"] == 0
    assert report["lid_shape_keys"] == 4
    assert len(report["eye_objects"]) == 4
    assert sum("upper_lid" in name for name in report["eye_objects"]) == 2
    assert sum("lower_lid" in name for name in report["eye_objects"]) == 2
    assert report["status"] == "visual_probe_only"


def test_eye_socket_cut_requires_retopology_after_local_weld(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "eye-cut.json"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "inspect_trellis_eye_cut.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-hero-skin-v3.blend"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    medium = json.loads(target.read_text())[1]
    assert medium["selected_faces"] > 400
    assert medium["border_edges"] > 500
    assert len(medium["border_components"]) > 1
    assert int(medium["degree_histogram"].get("4", 0)) > 0


def test_quad_retopology_can_be_closed_but_is_only_a_probe(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    quads = tmp_path / "quads.blend"
    closed = tmp_path / "closed.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "quadriflow_clean_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-skin-clean-v1.blend"), str(quads)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    quad_report = json.loads(quads.with_suffix(".json").read_text())
    assert quad_report["operator_result"] == ["FINISHED"]
    assert quad_report["quads"] > 5_000
    assert quad_report["boundary_edges"] > 0
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "close_quad_holes.py"),
         "--", str(quads), str(closed)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(closed.with_suffix(".json").read_text())
    assert report["nonmanifold_edges_after"] == 0
    assert report["quads"] > 5_000
    assert report["triangles"] < 15_000
    assert report["status"] == "topology_probe_only"


def test_mesh_deform_binds_hero_without_claiming_visual_acceptance(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "mesh-deform.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "mesh_deform_hero_probe.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-skin-clean-rig-v1.blend"),
         str(CANDIDATES / "trellis2-forest-spirit-lod-probe-v1.glb"), str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["bound"]
    assert report["hero_triangles"] == 72_328
    assert report["status"] == "deformation_probe_only"


def test_mobile_eye_socket_is_closed_and_retains_the_31_bone_rig(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "mobile-eye-socket.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "rebuild_mobile_eye_socket.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-skin-clean-rig-v1.blend"),
         str(target)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    report = json.loads(target.with_suffix(".json").read_text())
    assert target.stat().st_size > 0
    assert report["source_bones"] == 31
    assert report["source_triangles"] == 14_958
    assert set(report["eyes"]) == {"outer", "frontal"}
    assert [eye["boundary_edges"] for eye in report["eyes"].values()] == [13, 13]
    assert report["body_nonmanifold_edges"] == 0
    assert report["total_triangles"] == report["body_triangles"] + 720
    assert report["status"] == "visual_candidate_only"


@pytest.mark.parametrize("script", ["rebuild_mobile_almond_eyes.py",
                                    "rebuild_mobile_almond_eyes_v5.py"])
def test_almond_eye_retopology_is_real_geometry_but_stays_out_of_phone(tmp_path, script):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "almond-eyes.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / script),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"),
         str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert report["body_nonmanifold_edges"] == 0
    assert set(report["eyes"]) == {"outer", "frontal"}
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["blink_moved_vertices"] > 40
    assert len(report["eye_meshes"]) == 4
    assert report["status"] == "visual_candidate_only"


def test_mobile_eye_paint_spans_multiple_uv_islands(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    output = tmp_path / "eye-uv.json"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "audit_mobile_eye_uv.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"), str(output)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr
    report = json.loads(output.read_text())
    assert report["atlas_size"] == [2048, 2048]
    assert report["source_triangles"] == 14_958
    for eye in report["eyes"].values():
        assert sum(eye["uv_island_sizes"]) == eye["triangles"]
        assert len(eye["uv_island_sizes"]) > 1
        assert eye["uv_bounds"][1][0] - eye["uv_bounds"][0][0] > 0.5


def test_separate_face_panel_keeps_original_appearance_and_rig(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    from PIL import Image, ImageChops, ImageStat

    source = CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"
    region_report = tmp_path / "face-region.json"
    region = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "probe_mobile_face_region.py"),
         "--", str(source), str(region_report)],
        capture_output=True, text=True, timeout=120,
    )
    assert region.returncode == 0 and "Traceback" not in region.stdout + region.stderr
    selected = json.loads(region_report.read_text())["regions"][0]
    assert selected["face_components"][0] == 236
    assert selected["largest_boundary_loops"] == [60]
    assert selected["largest_eye_triangles"] == {"outer": 31, "frontal": 27}

    panel = tmp_path / "face-panel.blend"
    split = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "split_mobile_face_panel.py"),
         "--", str(source), str(panel)],
        capture_output=True, text=True, timeout=120,
    )
    assert split.returncode == 0 and "Traceback" not in split.stdout + split.stderr
    report = json.loads(panel.with_suffix(".json").read_text())
    assert report["source_faces"] == report["body_faces"] + report["face_panel_faces"] == 14_958
    assert report["face_panel_vertices"] == 149
    assert report["body_shape_keys"] == report["face_panel_shape_keys"] == ["Basis", "Breathe"]
    assert report["normal_source_hidden"] is True
    assert report["status"] == "face_retopology_substrate_only"

    render = CANDIDATES / "render_trellis_eye_probe.py"
    for asset, prefix in ((source, tmp_path / "original"), (panel, tmp_path / "split")):
        result = subprocess.run(
            [blender, "-b", "--python", str(render), "--", str(asset), str(prefix)],
            capture_output=True, text=True, timeout=120,
        )
        assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr
    original_image = Image.open(tmp_path / "original-source.png").convert("RGB")
    split_image = Image.open(tmp_path / "split-source.png").convert("RGB")
    difference = ImageStat.Stat(ImageChops.difference(original_image, split_image))
    assert max(difference.mean) < 0.05


def test_face_atlas_has_one_uv_island_and_preserves_closeup(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    from PIL import Image, ImageChops, ImageStat

    source = CANDIDATES / "trellis2-forest-spirit-mobile-nearest-color-v2.blend"
    panel = CANDIDATES / "trellis2-forest-spirit-mobile-face-panel-v2.blend"
    baked = tmp_path / "face-atlas.blend"
    bake = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "bake_mobile_face_atlas.py"),
         "--", str(panel), str(baked), "1024"],
        capture_output=True, text=True, timeout=120,
    )
    assert bake.returncode == 0 and "Traceback" not in bake.stdout + bake.stderr
    report = json.loads(baked.with_suffix(".json").read_text())
    assert report["face_triangles"] == 236
    assert report["uv_island_sizes"] == [236]
    assert report["atlas_size"] == 1024
    assert report["sampled_texels"] > 300_000
    assert report["overlap_texels"] < 0.02 * report["sampled_texels"]
    assert report["source_distance_p95_m"] < 1e-5
    assert report["shape_keys"] == ["Basis", "Breathe"]
    assert report["status"] == "face_atlas_review_only"
    assert Image.open(tmp_path / "face-atlas-color.png").size == (1024, 1024)

    render = CANDIDATES / "render_trellis_eye_probe.py"
    for asset, prefix in ((source, tmp_path / "original"), (baked, tmp_path / "baked")):
        result = subprocess.run(
            [blender, "-b", "--python", str(render), "--", str(asset), str(prefix)],
            capture_output=True, text=True, timeout=120,
        )
        assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr
    original_image = Image.open(tmp_path / "original-source.png").convert("RGB")
    baked_image = Image.open(tmp_path / "baked-source.png").convert("RGB")
    difference = ImageChops.difference(original_image, baked_image)
    assert max(ImageStat.Stat(difference).mean) < 0.1
    assert max(ImageStat.Stat(difference.crop((300, 350, 650, 600))).mean) < 0.3


def test_joined_face_has_closed_topology_and_keeps_approved_open_eyes(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    from PIL import Image, ImageChops, ImageStat

    target = tmp_path / "joined-face.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "join_mobile_face_panel.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-face-atlas-v3.blend"),
         str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert (report["faces"], report["vertices"], report["welded_boundary_pairs"]) == (
        14_958, 7_323, 60)
    assert report["open_edges"] == report["nonmanifold_edges"] == 0
    assert report["bones"] == 31
    assert report["shape_keys"] == ["Basis", "Breathe"]
    assert len(report["materials"]) == 2
    assert report["unweighted_vertices"] == 0
    assert report["vertices_over_four_influences"] > 0
    assert report["vertices_losing_over_ten_percent_if_capped"] > 0

    prefix = tmp_path / "joined-front"
    render = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "render_trellis_eye_probe.py"),
         "--", str(target), str(prefix), "character_front"],
        capture_output=True, text=True, timeout=120,
    )
    assert render.returncode == 0 and "Traceback" not in render.stdout + render.stderr
    reference = Image.open(
        CANDIDATES / "trellis2-forest-spirit-mobile-baseline-character-front-source.png"
    ).convert("RGB")
    actual = Image.open(tmp_path / "joined-front-source.png").convert("RGB")
    assert max(ImageStat.Stat(ImageChops.difference(reference, actual)).mean) < 0.15


def test_four_influence_limit_is_not_promoted_when_lift_skin_gets_worse(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "four-influence.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "limit_mobile_skin_influences.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-joined-face-baseline-v1.blend"),
         str(CANDIDATES / "trellis2-forest-spirit-mobile-action-library-v1.blend"), str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["maximum_influences"] == 4
    assert report["bones"] == 31
    assert report["pose_drift"]["WB_FS_v1.0_LiftIn@1"]["max_m"] < 1e-5
    assert report["pose_drift"]["WB_FS_v1.0_LiftIn@23"]["max_m"] > 0.02
    assert report["lift_edge_stretch"]["uncapped"]["over_1_5x"] == 0
    assert report["lift_edge_stretch"]["limited"]["over_1_5x"] > 0
    assert report["status"] == "four_influence_deformation_review_only"


def test_face_eye_substrate_has_real_sockets_and_blink_without_phone_swap(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = CANDIDATES / "trellis2-forest-spirit-mobile-face-atlas-v3.blend"
    skin = tmp_path / "skin.blend"
    cleared = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "clear_mobile_face_eye_paint.py"),
         "--", str(source), str(skin), "preserve_brow"],
        capture_output=True, text=True, timeout=120,
    )
    assert cleared.returncode == 0 and "Traceback" not in cleared.stdout + cleared.stderr
    skin_report = json.loads(skin.with_suffix(".json").read_text())
    assert skin_report["preserve_brow"] is True
    assert skin_report["eye_triangles"] == {"outer": 36, "frontal": 33}
    assert 60_000 < skin_report["masked_texels"] < 80_000
    assert skin_report["shape_keys"] == ["Basis", "Breathe"]

    eyes = tmp_path / "face-eyes.blend"
    rebuilt = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_face_eyes_v2.py"),
         "--", str(skin), str(eyes)],
        capture_output=True, text=True, timeout=120,
    )
    assert rebuilt.returncode == 0 and "Traceback" not in rebuilt.stdout + rebuilt.stderr
    report = json.loads(eyes.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert report["panel_boundary_edges"] == 60
    assert report["body_triangles"] < 500
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["blink_moved_vertices"] >= 100
    assert all(eye["boundary_edges"] == 26 for eye in report["eyes"].values())
    assert len(report["eye_meshes"]) == 4
    assert report["status"] == "visual_candidate_only"


def test_thick_lid_probe_has_skinned_geometry_and_blink(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "thick-lids.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_face_eyes_v4.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-face-skin-v2.blend"), str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0 and "Traceback" not in result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert report["panel_boundary_edges"] == 60
    assert report["body_triangles"] == 568
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["blink_moved_vertices"] == 156
    assert all(eye["lid_lip_vertices"] == 26 for eye in report["eyes"].values())
    assert report["status"] == "visual_candidate_only"


def test_sculpted_face_preserves_boundary_rig_and_blink_controls(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    sculpted = tmp_path / "socket-sculpt.blend"
    sculpt = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "sculpt_mobile_face_sockets_v2.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-face-skin-v1.blend"),
         str(sculpted)],
        capture_output=True, text=True, timeout=120,
    )
    assert sculpt.returncode == 0 and "Traceback" not in sculpt.stdout + sculpt.stderr
    report = json.loads(sculpted.with_suffix(".json").read_text())
    assert report["sculpted_faces"] == 830
    assert report["boundary_vertices"] == 60 and report["boundary_moved"] == 0
    assert report["moved_vertices"] > 300 and report["smoothed_vertices"] > 300
    assert report["maximum_displacement_m"] < 0.008
    assert report["shape_keys"] == ["Basis", "Breathe"]
    assert report["bones"] == 31

    eyes = tmp_path / "sculpted-eyes.blend"
    built = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_sculpted_face_eyes.py"),
         "--", str(sculpted), str(eyes)],
        capture_output=True, text=True, timeout=120,
    )
    assert built.returncode == 0 and "Traceback" not in built.stdout + built.stderr
    eye_report = json.loads(eyes.with_suffix(".json").read_text())
    assert eye_report["source_bones"] == 31
    assert eye_report["panel_boundary_edges"] == 60
    assert eye_report["body_triangles"] == 1_012
    assert eye_report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert eye_report["blink_moved_vertices"] > 150
    assert eye_report["status"] == "visual_candidate_only"


def test_painted_eye_blink_probe_preserves_open_face_and_stays_unshipped(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = CANDIDATES / "trellis2-forest-spirit-mobile-face-atlas-v3.blend"
    target = tmp_path / "painted-eye-blink.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_painted_eye_blink_probe.py"),
         "--", str(source), str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["blink_moved_vertices"] > 500
    assert report["forehead_vertices_moved"] == 0
    assert report["boundary_vertices_unchanged"]
    assert report["status"] == "visual_candidate_only"
    assert not (ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritBlink.usdz").exists()


def test_refined_eye_proportions_keep_shared_rig_but_do_not_replace_phone(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "refined-eyes.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "refine_mobile_sculpted_eyes.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-sculpted-eyes-v2.blend"),
         str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert all(count > 20 for count in report["adjusted_lid_vertices"].values())
    assert report["status"] == "visual_candidate_only"
    assert not (ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritBlink.usdz").exists()


def test_joined_eye_probe_has_closed_head_and_blink_but_stays_unshipped(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    source = CANDIDATES / "trellis2-forest-spirit-mobile-joined-socket-v1.blend"
    target = tmp_path / "joined-eyes.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_joined_face_eyes.py"),
         "--", str(source), str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert report["panel_boundary_edges"] == 0
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["blink_moved_vertices"] > 150
    assert set(report["eyes"]) == {"outer", "frontal"}
    assert all(eye["boundary_edges"] >= 20 for eye in report["eyes"].values())
    assert report["status"] == "visual_candidate_only"
    assert not (ROOT / "apps/ios/WildboundApp/Assets/ForestSpiritBlink.usdz").exists()


def test_joined_eye_texture_projection_uses_approved_atlas_uv(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "textured-eyes.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "texture_mobile_joined_face_eyes.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-joined-eyes-v1.blend"),
         str(CANDIDATES / "trellis2-forest-spirit-mobile-face-atlas-v3.blend"),
         str(CANDIDATES / "trellis2-forest-spirit-mobile-face-atlas-v3-color.png"),
         str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert set(report["eyes"]) == {"outer", "frontal"}
    assert all(eye["faces"] == 192 for eye in report["eyes"].values())
    for eye in report["eyes"].values():
        left, bottom, right, top = eye["uv_bounds"]
        assert 0 < left < right < 1
        assert 0 < bottom < top < 1
    assert report["status"] == "visual_candidate_only"


def test_slanted_joined_eye_probe_keeps_two_separate_manifold_sockets(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "slanted-eyes.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_joined_face_eyes_slanted.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-joined-socket-v1.blend"),
         str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["source_bones"] == 31
    assert report["panel_boundary_edges"] == 0
    assert set(report["eyes"]) == {"outer", "frontal"}
    assert all(eye["boundary_edges"] >= 25 for eye in report["eyes"].values())
    assert report["shape_keys"] == ["Basis", "Breathe", "Blink"]
    assert report["status"] == "visual_candidate_only"


def test_iris_crop_probe_uses_small_atlas_regions_and_removes_duplicate_pupil(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "iris-crop.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "map_mobile_iris_atlas.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-joined-eyes-v3-slanted.blend"),
         str(CANDIDATES / "trellis2-forest-spirit-mobile-face-atlas-v3-color.png"),
         str(target)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert set(report["eyes"]) == {"outer", "frontal"}
    for eye in report["eyes"].values():
        left, bottom, right, top = eye["uv_bounds"]
        assert right - left < 0.08
        assert top - bottom < 0.08
        assert eye["faces"] == 192
    assert report["status"] == "visual_candidate_only"


def test_facial_morph_probe_preserves_closed_head_and_shared_rig(tmp_path):
    blender = shutil.which("blender")
    if not blender:
        pytest.skip("Blender CLI is unavailable")
    target = tmp_path / "facial-morphs.blend"
    result = subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "build_mobile_facial_morphs.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-mobile-joined-face-baseline-v1.blend"),
         str(target), "2.5"],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(target.with_suffix(".json").read_text())
    assert report["bones"] == 31
    assert report["open_edges"] == report["nonmanifold_edges"] == 0
    assert report["seam_vertices"] == 60
    assert report["shape_keys"][:2] == ["Basis", "Breathe"]
    assert len(report["morphs"]) == 6
    assert all(morph["moved_vertices"] >= 15 for morph in report["morphs"].values())
    assert report["status"] == "visual_candidate_only"


def test_nearest_surface_mobile_color_and_idle_export_are_structurally_valid(tmp_path):
    blender = shutil.which("blender")
    usdchecker = shutil.which("usdchecker")
    if not blender or not usdchecker:
        pytest.skip("Blender and USD validation CLI are required")
    low = tmp_path / "nearest-color.blend"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "bake_trellis_nearest_surface_color.py"),
         "--", str(CANDIDATES / "trellis2-forest-spirit-skin-clean-rig-v1.blend"),
         str(low), "512"],
        check=True, capture_output=True, text=True, timeout=120,
    )
    bake = json.loads(low.with_suffix(".json").read_text())
    assert bake["source_triangles"] == 289_312
    assert bake["mobile_triangles"] == 14_958
    assert bake["bones"] == 31
    assert bake["missed_texels"] == 0
    assert bake["sampled_texels"] > 0.2 * 512 * 512
    assert bake["distance_p95_m"] < 0.005

    package = tmp_path / "mobile-candidate.usdz"
    subprocess.run(
        [blender, "-b", "--python", str(CANDIDATES / "export_mobile_nearest_color_usdz.py"),
         "--", str(low), str(CANDIDATES / "trellis2-forest-spirit-hero-idle-v5-pawclean.blend"),
         str(package)],
        check=True, capture_output=True, text=True, timeout=120,
    )
    exported = json.loads(package.with_suffix(".json").read_text())
    assert exported["mesh_triangles"] == 14_958
    assert exported["bones"] == 31
    assert exported["shape_keys"] == ["Basis", "Breathe"]
    assert exported["breathing_vertices"] > 1_000
    assert 0.003 < exported["max_breath_displacement_m"] < 0.005
    assert exported["frame_range"] == [1, 241]
    assert exported["action"] == "WB_FS_v1.0_HeroIdle_8s_review"
    assert package.with_suffix(".blend").stat().st_size == exported["editable_blend_bytes"]
    assert exported["editable_objects"] == [
        "WB_FS_TRELLIS_deformation_probe", "WB_FS_v1.0_continuous_mobile_probe"
    ]
    with zipfile.ZipFile(package) as archive:
        assert any(name.endswith(".png") for name in archive.namelist())
        assert any(name.endswith(".usdc") for name in archive.namelist())
    checked = subprocess.run(
        [usdchecker, "--arkit", str(package)], capture_output=True, text=True, timeout=120,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert "Success!" in checked.stdout + checked.stderr
