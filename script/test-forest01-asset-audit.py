"""Run with blender -b --python script/test-forest01-asset-audit.py."""

import importlib.util
from pathlib import Path

import bpy


source = Path(__file__).with_name("audit-forest01-asset.py")
spec = importlib.util.spec_from_file_location("forest01_audit", source)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

mesh = bpy.data.meshes.new("audit fixture")
mesh.from_pydata(
    [(0, 0, 0), (1, 0, 0), (0, 1, 0), (2, 0, 0), (3, 0, 0), (2, 1, 0)],
    [],
    [(0, 1, 2), (3, 4, 5)],
)
assert audit.connected_components(mesh) == [3, 3]

model = Path(__file__).resolve().parents[1] / "apps/godot/WildboundLifeLab/assets/models/forest01-pixal3d-rigged.glb"
report = audit.inspect(model)
assert report["vertices"] > 200_000
assert report["mesh_components"] > 10_000
assert report["largest_component_fraction"] < 0.01
assert report["face_controls"] == {
    "blink": True,
    "mouth": False,
    "smile": False,
    "surprise": False,
    "tongue": False,
}
assert report["four_paw_controls"]
assert not report["missing_actions"]
assert not report["ready_for_expression_and_groom_review"]

reference = model.parent / "reference/bake3d-fox-animated.glb"
reference_report = audit.inspect(reference)
assert reference_report["four_paw_controls"]
assert not any(reference_report["face_controls"].values())
assert "Groom" in reference_report["missing_actions"]
assert not reference_report["ready_for_expression_and_groom_review"]
print("Forest 01 asset audit tests passed", flush=True)
