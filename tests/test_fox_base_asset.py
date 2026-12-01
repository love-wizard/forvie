"""Structural guardrail for the downloaded Forest 01 candidate model."""

import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "art/forest01/fox-base/fox-original.glb"
FOX_BASE = ROOT / "art/forest01/fox-base"


class FoxBaseAssetTest(unittest.TestCase):
    def test_rigged_textured_model_and_provenance(self):
        data = MODEL.read_bytes()
        self.assertEqual(data[:4], b"glTF")
        self.assertEqual(struct.unpack_from("<I", data, 8)[0], len(data))
        json_length = struct.unpack_from("<I", data, 12)[0]
        gltf = json.loads(data[20 : 20 + json_length])

        extras = gltf["asset"]["extras"]
        self.assertIn("Alexei Ostapenko", extras["author"])
        self.assertIn("CC BY 4.0", extras["license"])
        self.assertIn("4e37c303f8a241aaa2511bd9f3019273", extras["source"])

        triangles = sum(
            gltf["accessors"][primitive["indices"]]["count"] // 3
            for mesh in gltf["meshes"]
            for primitive in mesh["primitives"]
        )
        self.assertLessEqual(triangles, 20_000)
        self.assertGreaterEqual(len(gltf["skins"][0]["joints"]), 30)
        self.assertGreaterEqual(len(gltf["images"]), 3)
        self.assertTrue(gltf["animations"])
        self.assertTrue(all(not primitive.get("targets") for mesh in gltf["meshes"] for primitive in mesh["primitives"]))

    def test_material_study_preserves_fox_rig_and_original_atlas(self):
        blender = shutil.which("blender")
        if blender is None:
            self.skipTest("Blender CLI is unavailable")
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "fox-moss-study.blend"
            result = subprocess.run(
                [blender, "-b", "--python", str(FOX_BASE / "build_forest_moss_material_v2.py"),
                 "--", str(FOX_BASE / "fox-forest-study.blend"), str(output)],
                capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stdout + result.stderr)
            report = json.loads(output.with_suffix(".json").read_text())
            self.assertEqual(report["bones"], 40)
            self.assertEqual(len(report["fox_meshes"]), 2)
            self.assertEqual(report["original_image"], "Fox_base_color")
            self.assertEqual(report["original_image_size"], [2048, 2048])
            self.assertTrue(report["actions"])
            self.assertEqual(report["status"], "forest_palette_review_only")

    def test_hsv_palette_study_preserves_waking_animation(self):
        blender = shutil.which("blender")
        if blender is None:
            self.skipTest("Blender CLI is unavailable")
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "fox-hsv-palette.blend"
            result = subprocess.run(
                [blender, "-b", "--python", str(FOX_BASE / "build_fox_forest_palette_v1.py"),
                 "--", str(FOX_BASE / "fox-forest-study.blend"), str(output)],
                capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stdout + result.stderr)
            report = json.loads(output.with_suffix(".json").read_text())
            self.assertEqual(report["bones"], 40)
            self.assertEqual(len(report["fox_meshes"]), 2)
            self.assertEqual(report["original_image_size"], [2048, 2048])
            self.assertIn("root.001|Waking Up", report["actions"])
            self.assertEqual(report["status"], "forest_palette_visual_review_only")

    def test_uv_mask_keeps_cream_fur_and_recolors_warm_fur(self):
        import cv2
        import numpy as np
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            mask_path = Path(directory) / "forest-fur-mask.png"
            source_path = FOX_BASE / "fox-base-color.png"
            result = subprocess.run(
                [sys.executable, str(FOX_BASE / "build_fox_uv_region_mask.py"),
                 str(source_path), str(mask_path)],
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            source = cv2.imread(str(source_path))
            mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
            self.assertEqual(mask.shape, (2048, 2048))
            hsv = cv2.cvtColor(source, cv2.COLOR_BGR2HSV)
            opaque = np.max(source, axis=2) > 8
            cream = opaque & (hsv[:, :, 1] < 40) & (hsv[:, :, 2] > 180)
            warm = (opaque & (hsv[:, :, 0] >= 5) & (hsv[:, :, 0] <= 25)
                    & (hsv[:, :, 1] > 120) & (hsv[:, :, 2] > 80))
            self.assertGreater(int(cream.sum()), 100_000)
            self.assertGreater(int(warm.sum()), 1_000_000)
            self.assertLess(float(mask[cream].mean()), 20)
            self.assertGreater(float(mask[warm].mean()), 220)
            self.assertEqual(int(np.count_nonzero(mask[~opaque])), 0)

    def test_uv_palette_preserves_fox_rig_pbr_and_waking_animation(self):
        blender = shutil.which("blender")
        if blender is None:
            self.skipTest("Blender CLI is unavailable")
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "fox-uv-palette.blend"
            result = subprocess.run(
                [blender, "-b", "--python", str(FOX_BASE / "apply_fox_uv_forest_palette.py"),
                 "--", str(FOX_BASE / "fox-forest-study.blend"),
                 str(FOX_BASE / "fox-forest-fur-mask-v2.png"), str(output)],
                capture_output=True, text=True, timeout=120,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(output.with_suffix(".json").read_text())
            self.assertEqual(report["bones"], 40)
            self.assertEqual(len(report["fox_meshes"]), 2)
            self.assertEqual(report["original_image_size"], [2048, 2048])
            self.assertEqual(report["mask_image_size"], [2048, 2048])
            self.assertIn("root.001|Waking Up", report["actions"])
            self.assertEqual(report["status"], "uv_palette_visual_review_only")


if __name__ == "__main__":
    unittest.main()
