#!/usr/bin/env python3
"""Create a frame-index-labeled phone-action sheet and motion diagnostics.

This never approves an action. Inspect the resulting sheet at phone size.
The optional silhouette metric expects a dark background and a crop around the pet.
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def aligned_mask(mask: np.ndarray) -> tuple[np.ndarray, tuple[float, float]]:
    ys, xs = np.nonzero(mask)
    if len(xs) < 100:
        raise ValueError("Fewer than 100 foreground pixels in the pet crop")
    center = (float(xs.mean()), float(ys.mean()))
    target = (mask.shape[1] / 2, mask.shape[0] / 2)
    transform = np.float32([[1, 0, target[0] - center[0]],
                            [0, 1, target[1] - center[1]]])
    aligned = cv2.warpAffine(mask.astype(np.uint8), transform,
                             (mask.shape[1], mask.shape[0]),
                             flags=cv2.INTER_NEAREST)
    return aligned.astype(bool), center


def silhouette_change(first: np.ndarray, second: np.ndarray) -> float:
    """Centroid-aligned Jaccard distance; whole-pet travel is discounted."""
    first_aligned, _ = aligned_mask(first)
    second_aligned, _ = aligned_mask(second)
    union = np.count_nonzero(first_aligned | second_aligned)
    if not union:
        raise ValueError("Empty aligned silhouettes")
    return float(1 - np.count_nonzero(first_aligned & second_aligned) / union)


def selected_frame(index: int, start: int, end: int, stride: int) -> bool:
    """Frame indices stay stable when simulator movie timestamps are irregular."""
    return start <= index < end and (index - start) % stride == 0


def write_contact_sheet(frames: list[tuple[int, np.ndarray]], output: Path,
                        tile_width: int = 300, columns: int = 4) -> None:
    if not frames:
        raise ValueError("No phone frames to display")
    source_height, source_width = frames[0][1].shape[:2]
    image_height = round(source_height * tile_width / source_width)
    tile_height = image_height + 32
    rows = (len(frames) + columns - 1) // columns
    canvas = np.zeros((rows * tile_height, columns * tile_width, 3), dtype=np.uint8)
    for index, (frame_number, frame) in enumerate(frames):
        row, column = divmod(index, columns)
        x, y = column * tile_width, row * tile_height
        image = cv2.resize(frame, (tile_width, image_height),
                           interpolation=cv2.INTER_AREA)
        canvas[y + 32:y + tile_height, x:x + tile_width] = image
        cv2.putText(canvas, f"frame {frame_number}", (x + 8, y + 23),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1,
                    cv2.LINE_AA)
    output.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(output), canvas):
        raise ValueError(f"Could not write contact sheet: {output}")


def audit(video: Path, start: int, end: int, crop: tuple[int, int, int, int],
          sample_every: int, rgb_min: tuple[int, int, int],
          sheet: Path | None = None) -> dict:
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise ValueError(f"Cannot open video: {video}")
    try:
        if end <= start or sample_every <= 0:
            raise ValueError("Invalid frame window or sample stride")
        x1, y1, x2, y2 = crop
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not (0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
            raise ValueError("Crop is outside the video frame")

        samples: list[tuple[int, np.ndarray, tuple[float, float]]] = []
        review_frames: list[tuple[int, np.ndarray]] = []
        missing_pet_frames: list[int] = []
        frame_index = 0
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            current = frame_index
            frame_index += 1
            if current >= end:
                break
            if not selected_frame(current, start, end, sample_every):
                continue
            cropped = frame[y1:y2, x1:x2]
            review_frames.append((current, cropped))
            rgb = cropped[:, :, ::-1]
            foreground = np.all(rgb > np.array(rgb_min, dtype=np.uint8), axis=2)
            try:
                aligned, center = aligned_mask(foreground)
            except ValueError:
                missing_pet_frames.append(current)
                continue
            samples.append((current, aligned, center))

        if len(samples) < 3:
            raise ValueError("Need at least three sampled pet frames")
        if sheet:
            write_contact_sheet(review_frames, sheet)
        distances = []
        for (_, first, _), (_, second, _) in zip(samples, samples[1:]):
            union = np.count_nonzero(first | second)
            distances.append(1 - np.count_nonzero(first & second) / union)
        percentile90 = float(np.percentile(distances, 90))
        centers = np.array([sample[2] for sample in samples])
        travel = float(np.linalg.norm(centers - centers[0], axis=1).max())
        return {
            "video": str(video), "crop_xyxy": list(crop),
            "window_frames": [start, end], "sample_every_frames": sample_every,
            "foreground_rgb_min": list(rgb_min),
            "missing_pet_frames": missing_pet_frames,
            "sample_frame_indices": [sample[0] for sample in samples],
            "adjacent_silhouette_changes": [round(float(value), 5) for value in distances],
            "silhouette_change_p90": round(percentile90, 5),
            "max_centroid_travel_pixels": round(travel, 2),
            "contact_sheet": str(sheet) if sheet else None,
            "decision": "human_visual_review_required",
        }
    finally:
        capture.release()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--start-frame", type=int, required=True)
    parser.add_argument("--end-frame", type=int, required=True)
    parser.add_argument("--crop", type=int, nargs=4, required=True,
                        metavar=("X1", "Y1", "X2", "Y2"))
    parser.add_argument("--sample-every", type=int, default=6,
                        help="Sample one frame out of this many source frames")
    parser.add_argument("--foreground-rgb-min", type=int, nargs=3,
                        default=(65, 65, 25), metavar=("R", "G", "B"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sheet", type=Path,
                        help="Write a frame-index-labeled contact sheet of sampled phone frames")
    args = parser.parse_args()
    result = audit(args.video, args.start_frame, args.end_frame, tuple(args.crop),
                   args.sample_every, tuple(args.foreground_rgb_min), args.sheet)
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
