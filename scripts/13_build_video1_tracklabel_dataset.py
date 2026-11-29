"""Build a classifier dataset from Take 1 crops labelled by manual track review.

Labels come from inputs/vehicle_metadata.csv (body_class_gt) joined to the
manually crosswalked detections. Only Video 1 is used for training; validation
is copied from the external Kaggle clean val split. Video 2-4 are untouched.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import cv2


ROOT = Path(__file__).resolve().parents[1]
CLASSES = ("MPV", "Sedan", "Hatchback")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--metadata", type=Path, default=ROOT / "inputs/vehicle_metadata.csv")
    ap.add_argument("--detections", type=Path,
                    default=ROOT / "outputs/tracking/take1_car_01/detections_subject_mapped.csv")
    ap.add_argument("--video", type=Path, default=ROOT / "data/take1.mp4")
    ap.add_argument("--kaggle-val", type=Path,
                    default=ROOT / "datasets/indonesian_cars_3class_deduplicated_v1/val")
    ap.add_argument("--out-dir", type=Path,
                    default=ROOT / "outputs/classifier_dataset_video1_tracklabels")
    ap.add_argument("--per-class", type=int, default=360)
    ap.add_argument("--kaggle-val-per-class", type=int, default=200)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    labels = {r["vehicle_id"]: r["body_class_gt"]
              for r in read_csv(args.metadata) if r.get("vehicle_id", "").startswith("CAL_")}
    by_class: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for row in read_csv(args.detections):
        vid = (row.get("subject_id") or "").strip()
        cls = labels.get(vid)
        if cls not in CLASSES:
            continue
        by_class[cls][vid].append(row)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    for split in ("train", "val", "test"):
        for cls in CLASSES:
            (args.out_dir / split / cls).mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(args.video))
    counts: dict[str, dict[str, int]] = {}
    for cls in CLASSES:
        vehicles = sorted(by_class[cls])
        if not vehicles:
            raise ValueError(f"No Video 1 rows for class {cls}")
        per_vehicle = max(1, args.per_class // len(vehicles))
        selected: list[tuple[str, dict]] = []
        for vid in vehicles:
            rows = sorted(by_class[cls][vid], key=lambda r: int(float(r["frame_idx"])))
            if len(rows) > per_vehicle:
                idx = sorted(rng.sample(range(len(rows)), per_vehicle))
                rows = [rows[i] for i in idx]
            selected.extend((vid, r) for r in rows)
        written = 0
        for vid, row in selected:
            frame_idx = int(float(row["frame_idx"]))
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ok, frame = cap.read()
            if not ok:
                continue
            x1, y1 = max(0, int(float(row["x1_px"]))), max(0, int(float(row["y1_px"])))
            x2, y2 = min(frame.shape[1], int(float(row["x2_px"]))), min(frame.shape[0], int(float(row["y2_px"])))
            if x2 <= x1 or y2 <= y1:
                continue
            name = f"{vid}_f{frame_idx:06d}.jpg"
            cv2.imwrite(str(args.out_dir / "train" / cls / name), frame[y1:y2, x1:x2])
            written += 1
        counts[cls] = {"train": written, "vehicles": len(vehicles)}
    cap.release()

    for cls in CLASSES:
        src = args.kaggle_val / cls
        files = sorted(src.glob("*.*")) if src.is_dir() else []
        if len(files) > args.kaggle_val_per_class:
            files = rng.sample(files, args.kaggle_val_per_class)
        for f in files:
            shutil.copy2(f, args.out_dir / "val" / cls / f.name)
        counts[cls]["val"] = len(files)

    summary = {
        "schema": "video1_tracklabelled_classifier_dataset_v1",
        "train_source": str(args.video),
        "label_source": "manual track->vehicle review crosswalk + vehicle_metadata.csv",
        "val_source": str(args.kaggle_val),
        "test_videos_used": [],
        "counts": counts,
    }
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
