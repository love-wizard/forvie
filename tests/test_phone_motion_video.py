"""The phone gate must separate pet travel from actual silhouette motion."""

import importlib.util
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")

SCRIPT = Path(__file__).resolve().parents[1] / "script/audit-phone-motion-video.py"
spec = importlib.util.spec_from_file_location("phone_motion_video", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_whole_pet_translation_is_not_a_new_pose():
    first = np.zeros((120, 120), dtype=bool)
    first[30:90, 30:70] = True
    second = np.zeros_like(first)
    second[30:90, 50:90] = True
    assert module.silhouette_change(first, second) == 0


def test_limb_motion_changes_silhouette_after_alignment():
    first = np.zeros((120, 120), dtype=bool)
    first[30:90, 30:70] = True
    second = first.copy()
    second[65:90, 70:90] = True
    assert module.silhouette_change(first, second) > 0.05


def test_empty_pet_crop_is_rejected():
    with pytest.raises(ValueError, match="foreground"):
        module.aligned_mask(np.zeros((120, 120), dtype=bool))


def test_frame_sampling_ignores_variable_movie_timestamps():
    assert module.selected_frame(24, 20, 40, 4)
    assert not module.selected_frame(25, 20, 40, 4)
    assert not module.selected_frame(40, 20, 40, 4)


def test_audit_writes_ordered_contact_sheet_from_frame_indices(tmp_path):
    video = tmp_path / "motion.mp4"
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"),
                             20, (100, 100))
    assert writer.isOpened()
    for index in range(8):
        frame = np.zeros((100, 100, 3), dtype=np.uint8)
        frame[20:70, 20:60] = (80, 150, 150)
        if index >= 4:
            frame[50:70, 60:80] = (80, 150, 150)
        writer.write(frame)
    writer.release()

    sheet = tmp_path / "sheet.jpg"
    report = module.audit(video, 0, 8, (0, 0, 100, 100), 2,
                          (65, 65, 25), sheet)
    assert report["sample_frame_indices"] == [0, 2, 4, 6]
    assert report["silhouette_change_p90"] > 0.05
    assert report["decision"] == "human_visual_review_required"
    assert cv2.imread(str(sheet)).shape == (332, 1200, 3)
