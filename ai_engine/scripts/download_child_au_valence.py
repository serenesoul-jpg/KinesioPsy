"""Download and stage the Mendeley Children's AU/Valence dataset.

Source: https://data.mendeley.com/datasets/3fgwr2bwc9/1
License: CC BY 4.0
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
STAGING = PUBLIC_ROOT / "staging" / "child_au_valence"
RAW = PUBLIC_ROOT / "raw" / "child_au_valence"
DATASET_ID = "PUB_CHILD_AU_VALENCE"
MENDELEY_ID = "3fgwr2bwc9"
VERSION = 1
API_BASE = "https://data.mendeley.com/public-api"
ACCEPT = "application/vnd.mendeley-public-dataset.1+json"
FOLDERS = {
    "AUs": "fbaff603-0ea5-4e74-9193-c9f7c4b98d32",
    "Valences": "20d18c2d-18dd-42b7-a816-f3616811a65a",
}


def fetch_json(url: str) -> Any:
    request = urllib.request.Request(url, headers={"Accept": ACCEPT, "User-Agent": "SomaMind-data-prep/0.1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def download(url: str, path: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "SomaMind-data-prep/0.1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        path.write_bytes(response.read())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sequence_id(filename: str) -> str:
    return re.sub(r"_(aus|valences)\.csv$", "", filename)


def count_data_rows(path: Path) -> int:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return max(sum(1 for _ in csv.reader(fh)) - 1, 0)


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    STAGING.mkdir(parents=True, exist_ok=True)

    all_files: dict[str, list[dict[str, Any]]] = {}
    for folder_name, folder_id in FOLDERS.items():
        folder_path = RAW / folder_name
        folder_path.mkdir(parents=True, exist_ok=True)
        url = f"{API_BASE}/datasets/{MENDELEY_ID}/files?folder_id={folder_id}&version={VERSION}"
        files = fetch_json(url)
        all_files[folder_name] = files
        for item in files:
            filename = item["filename"]
            target = folder_path / filename
            details = item["content_details"]
            if not target.exists():
                download(details["download_url"], target)
            expected = details.get("sha256_hash")
            actual = sha256(target)
            if expected and actual != expected:
                raise RuntimeError(f"sha256 mismatch for {target}: expected {expected}, got {actual}")

    metadata_path = STAGING / "mendeley_files.json"
    metadata_path.write_text(json.dumps(all_files, indent=2, ensure_ascii=False), encoding="utf-8")

    aus_by_seq = {sequence_id(item["filename"]): item for item in all_files["AUs"]}
    val_by_seq = {sequence_id(item["filename"]): item for item in all_files["Valences"]}
    sequences = sorted(set(aus_by_seq) & set(val_by_seq))

    manifest_path = STAGING / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as fh:
        fieldnames = [
            "asset_id",
            "dataset_id",
            "public_subject_id",
            "sequence_id",
            "split",
            "media_type",
            "source_path",
            "num_frames",
            "frame_rate",
            "access_status",
            "license_status",
            "notes",
        ]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for seq in sequences:
            au_file = RAW / "AUs" / aus_by_seq[seq]["filename"]
            val_file = RAW / "Valences" / val_by_seq[seq]["filename"]
            au_rows = count_data_rows(au_file)
            val_rows = count_data_rows(val_file)
            writer.writerow(
                {
                    "asset_id": f"PUB_CHILD_AU_VALENCE_{seq}",
                    "dataset_id": DATASET_ID,
                    "public_subject_id": "",
                    "sequence_id": seq,
                    "split": "public_unsplit",
                    "media_type": "tabular_timeseries",
                    "source_path": f"raw/child_au_valence/AUs/{au_file.name};raw/child_au_valence/Valences/{val_file.name}",
                    "num_frames": min(au_rows, val_rows),
                    "frame_rate": "",
                    "access_status": "public",
                    "license_status": "CC_BY_4_0",
                    "notes": f"paired_au_rows={au_rows};valence_rows={val_rows}",
                }
            )

    splits_path = STAGING / "splits.csv"
    with splits_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["asset_id", "split", "subset_source", "notes"])
        writer.writeheader()
        for seq in sequences:
            writer.writerow(
                {
                    "asset_id": f"PUB_CHILD_AU_VALENCE_{seq}",
                    "split": "public_unsplit",
                    "subset_source": "mendeley_version_1",
                    "notes": "no official split found in public metadata",
                }
            )

    labels_path = STAGING / "labels.csv"
    with labels_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "asset_id",
                "label_namespace",
                "label_name",
                "label_value",
                "start_frame",
                "end_frame",
                "annotator",
                "source_label",
                "notes",
            ],
        )
        writer.writeheader()
        for seq in sequences:
            val_file = RAW / "Valences" / val_by_seq[seq]["filename"]
            rows = count_data_rows(val_file)
            writer.writerow(
                {
                    "asset_id": f"PUB_CHILD_AU_VALENCE_{seq}",
                    "label_namespace": "child_au_valence",
                    "label_name": "valence_timeseries",
                    "label_value": f"raw/child_au_valence/Valences/{val_file.name}",
                    "start_frame": 0,
                    "end_frame": max(rows - 1, 0),
                    "annotator": "official",
                    "source_label": val_file.name,
                    "notes": "frame-level labels retained in source file; not SomaMind psychological ground truth",
                }
            )

    report = {
        "dataset_id": DATASET_ID,
        "source": "https://data.mendeley.com/datasets/3fgwr2bwc9/1",
        "license": "CC BY 4.0",
        "folders": {name: len(files) for name, files in all_files.items()},
        "paired_sequences": len(sequences),
        "missing_aus": sorted(set(val_by_seq) - set(aus_by_seq)),
        "missing_valences": sorted(set(aus_by_seq) - set(val_by_seq)),
    }
    (STAGING / "download_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
