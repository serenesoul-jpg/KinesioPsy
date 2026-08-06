"""Download and register a small COCO-Pose subset into data/mvp/public.

The script downloads a deterministic subset of image files, records them in
the public dataset registry, and writes normalized person-keypoint annotations.
"""

from __future__ import annotations

import csv
import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
COCO_ANN = PUBLIC_ROOT / "raw" / "coco" / "annotations_trainval2017" / "annotations" / "person_keypoints_train2017.json"
IMAGE_DIR = PUBLIC_ROOT / "raw" / "coco" / "images" / "train2017"


@dataclass(frozen=True)
class SampleRow:
    asset_id: str
    dataset_id: str
    public_subject_id: str
    media_type: str
    source_relpath: str
    split: str
    width: int
    height: int
    fps: str
    duration_sec: str
    license_gate: str
    download_status: str
    notes: str


def load_coco() -> dict[str, Any]:
    with COCO_ANN.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def keypoint_value(ann: dict[str, Any]) -> str:
    payload = {
        "annotation_id": ann["id"],
        "image_id": ann["image_id"],
        "bbox": ann.get("bbox"),
        "area": ann.get("area"),
        "iscrowd": ann.get("iscrowd"),
        "num_keypoints": ann.get("num_keypoints"),
        "keypoints": ann.get("keypoints"),
    }
    return json.dumps(payload, ensure_ascii=False)


def download_image(url: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.is_file() and out_path.stat().st_size > 0:
        return
    with urllib.request.urlopen(url) as response, out_path.open("wb") as fh:
        fh.write(response.read())


def append_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    existing = []
    if path.is_file():
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            existing = list(csv.DictReader(fh))

    indexed = {row[fieldnames[0]]: row for row in existing if row.get(fieldnames[0])}
    for row in rows:
        indexed[row[fieldnames[0]]] = {k: str(row.get(k, "")) for k in fieldnames}

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(indexed.values())


def write_quality_report(asset: SampleRow, image: dict[str, Any]) -> None:
    report_path = PUBLIC_ROOT / "quality_reports" / f"{asset.asset_id}.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "report_version": "public-v0.1",
        "dataset_id": asset.dataset_id,
        "asset_id": asset.asset_id,
        "source_image_id": image["id"],
        "file_name": image["file_name"],
        "width": image["width"],
        "height": image["height"],
        "accepted_for_training": False,
        "accepted_for_smoke_test": True,
        "notes": "COCO public benchmark asset; not a SomaMind psychological sample.",
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    coco = load_coco()
    images = {img["id"]: img for img in coco["images"]}
    anns_by_image: dict[int, list[dict[str, Any]]] = {}
    for ann in coco["annotations"]:
        if ann.get("category_id") != 1:
            continue
        if ann.get("num_keypoints", 0) <= 0:
            continue
        anns_by_image.setdefault(ann["image_id"], []).append(ann)

    target_image_ids = sorted(anns_by_image)[:5]
    asset_rows: list[dict[str, Any]] = []
    ann_rows: list[dict[str, Any]] = []
    quality_rows: list[dict[str, Any]] = []
    video_queue_rows: list[dict[str, Any]] = []

    for idx, image_id in enumerate(target_image_ids, start=1):
        image = images[image_id]
        asset_id = f"PUB_COCO_TRAIN_{image_id:012d}"
        public_subject_id = f"COCO_PERSON_{image_id:012d}"
        rel_path = f"raw/coco/images/train2017/{image['file_name']}"
        out_path = PUBLIC_ROOT / rel_path
        download_image(image["coco_url"], out_path)

        asset = SampleRow(
            asset_id=asset_id,
            dataset_id="PUB_COCO_POSE",
            public_subject_id=public_subject_id,
            media_type="image",
            source_relpath=rel_path,
            split="train",
            width=int(image["width"]),
            height=int(image["height"]),
            fps="",
            duration_sec="",
            license_gate="public",
            download_status="downloaded",
            notes="pose_only",
        )
        asset_rows.append(asset.__dict__)
        video_queue_rows.append(
            {
                "dataset_id": "PUB_COCO_POSE",
                "priority": "1",
                "access_status": "public",
                "license_status": "verify",
                "download_status": "downloaded_subset",
                "source_url": image["coco_url"],
                "next_action": "parse_and_register_assets",
                "notes": f"{asset_id}",
            }
        )
        write_quality_report(asset, image)
        quality_rows.append(
            {
                "asset_id": asset_id,
                "extractor": "coco_registration",
                "extractor_version": "0.1",
                "feature_path": "",
                "feature_schema": "",
                "quality_report_path": f"quality_reports/{asset_id}.json",
                "created_at": "",
                "notes": "registered public sample",
            }
        )

        for ann in anns_by_image[image_id]:
            ann_rows.append(
                {
                    "asset_id": asset_id,
                    "label_namespace": "coco_keypoint",
                    "label_name": f"person_instance_{ann['id']}",
                    "label_value": keypoint_value(ann),
                    "start_sec": "",
                    "end_sec": "",
                    "annotator": "official",
                    "source_annotation": f"person_keypoints_train2017:{ann['id']}",
                    "notes": "17-keypoint person annotation",
                }
            )

    append_csv(
        PUBLIC_ROOT / "assets.csv",
        [
            "asset_id",
            "dataset_id",
            "public_subject_id",
            "media_type",
            "source_relpath",
            "split",
            "width",
            "height",
            "fps",
            "duration_sec",
            "license_gate",
            "download_status",
            "notes",
        ],
        asset_rows,
    )
    append_csv(
        PUBLIC_ROOT / "annotations.csv",
        [
            "asset_id",
            "label_namespace",
            "label_name",
            "label_value",
            "start_sec",
            "end_sec",
            "annotator",
            "source_annotation",
            "notes",
        ],
        ann_rows,
    )
    append_csv(
        PUBLIC_ROOT / "feature_manifests.csv",
        [
            "asset_id",
            "extractor",
            "extractor_version",
            "feature_path",
            "feature_schema",
            "quality_report_path",
            "created_at",
            "notes",
        ],
        quality_rows,
    )
    append_csv(
        PUBLIC_ROOT / "download_queue.csv",
        [
            "dataset_id",
            "priority",
            "access_status",
            "license_status",
            "download_status",
            "source_url",
            "next_action",
            "notes",
        ],
        video_queue_rows,
    )

    # mark COCO as actively ingested in the queue
    queue_path = PUBLIC_ROOT / "download_queue.csv"
    rows = []
    with queue_path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        if row.get("dataset_id") == "PUB_COCO_POSE":
            row["download_status"] = "subset_downloaded"
            row["next_action"] = "expand_subset_or_parse_more_images"
            row["notes"] = "5-image COCO subset ingested"
    with queue_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "dataset_id",
                "priority",
                "access_status",
                "license_status",
                "download_status",
                "source_url",
                "next_action",
                "notes",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(json.dumps({"downloaded": len(target_image_ids), "dataset_id": "PUB_COCO_POSE"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
