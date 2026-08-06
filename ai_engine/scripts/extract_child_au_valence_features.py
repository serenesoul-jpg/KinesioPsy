"""Build normalized registry rows and summary features for the Mendeley Children's AU/Valence dataset."""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
RAW = PUBLIC_ROOT / "raw" / "child_au_valence"
STAGING = PUBLIC_ROOT / "staging" / "child_au_valence"
DERIVED = PUBLIC_ROOT / "derived" / "child_au_valence"
QUALITY = PUBLIC_ROOT / "quality_reports"
DATASET_ID = "PUB_CHILD_AU_VALENCE"


AU_COLUMNS = [
    "AU01_r", "AU02_r", "AU04_r", "AU05_r", "AU06_r", "AU07_r",
    "AU12_r", "AU14_r", "AU15_r", "AU17_r", "AU20_r", "AU25_r",
]


def read_au_csv(path: Path) -> tuple[list[str], dict[str, list[float]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = [c for c in reader.fieldnames or [] if c != "Image"]
        series = defaultdict(list)
        for row in reader:
            for col in cols:
                value = row.get(col, "")
                try:
                    series[col].append(float(value))
                except ValueError:
                    series[col].append(float("nan"))
        return cols, series


def read_valence_file(path: Path) -> list[float]:
    values: list[float] = []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        for idx, line in enumerate(fh):
            value = line.strip()
            if not value:
                continue
            if idx == 0 and value.replace("_", "").isalnum():
                continue
            try:
                values.append(float(value))
            except ValueError:
                continue
    return values


def slope(values: list[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    xs = list(range(n))
    x_mean = mean(xs)
    y_mean = mean(values)
    num = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, values))
    den = sum((x - x_mean) ** 2 for x in xs)
    return 0.0 if den == 0 else num / den


def safe_pstdev(values: list[float]) -> float:
    return pstdev(values) if len(values) > 1 else 0.0


def sequence_id_from_name(name: str) -> str:
    return name.replace("_aus.csv", "").replace("_valences.csv", "")


def build_registry() -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    assets: list[dict[str, str]] = []
    annotations: list[dict[str, str]] = []
    features: list[dict[str, str]] = []
    summary_rows: list[dict[str, str]] = []

    au_dir = RAW / "AUs"
    val_dir = RAW / "Valences"
    for au_path in sorted(au_dir.glob("*_aus.csv")):
        seq = sequence_id_from_name(au_path.name)
        val_path = val_dir / f"{seq}_valences.csv"
        if not val_path.exists():
            continue

        cols, series = read_au_csv(au_path)
        valences = read_valence_file(val_path)
        frame_count = min(len(next(iter(series.values()), [])), len(valences))

        asset_id = f"PUB_CHILD_AU_VALENCE_{seq}"
        assets.append(
            {
                "asset_id": asset_id,
                "dataset_id": DATASET_ID,
                "public_subject_id": "",
                "media_type": "tabular_timeseries",
                "source_relpath": f"raw/child_au_valence/AUs/{au_path.name}",
                "split": "public_unsplit",
                "width": "",
                "height": "",
                "fps": "",
                "duration_sec": "",
                "license_gate": "public",
                "download_status": "downloaded",
                "notes": f"paired_valence_file=raw/child_au_valence/Valences/{val_path.name}",
            }
        )

        annotations.append(
            {
                "asset_id": asset_id,
                "label_namespace": "child_au_valence",
                "label_name": "valence_timeseries",
                "label_value": f"raw/child_au_valence/Valences/{val_path.name}",
                "start_sec": "",
                "end_sec": "",
                "annotator": "official",
                "source_annotation": val_path.name,
                "notes": "frame-level valence sequence; not SomaMind psychological ground truth",
            }
        )

        row: dict[str, str] = {
            "asset_id": asset_id,
            "sequence_id": seq,
            "frame_count": str(frame_count),
            "valence_mean": f"{mean(valences):.6f}" if valences else "",
            "valence_std": f"{safe_pstdev(valences):.6f}" if valences else "",
            "valence_min": f"{min(valences):.6f}" if valences else "",
            "valence_max": f"{max(valences):.6f}" if valences else "",
            "valence_first": f"{valences[0]:.6f}" if valences else "",
            "valence_last": f"{valences[-1]:.6f}" if valences else "",
            "valence_slope": f"{slope(valences):.6f}" if valences else "",
        }
        for col in cols:
            values = [v for v in series.get(col, [])[:frame_count] if not math.isnan(v)]
            row[f"{col}_mean"] = f"{mean(values):.6f}" if values else ""
            row[f"{col}_std"] = f"{safe_pstdev(values):.6f}" if values else ""
            row[f"{col}_min"] = f"{min(values):.6f}" if values else ""
            row[f"{col}_max"] = f"{max(values):.6f}" if values else ""
            row[f"{col}_last"] = f"{values[-1]:.6f}" if values else ""
        summary_rows.append(row)

        features.append(
            {
                "asset_id": asset_id,
                "extractor": "child_au_valence_summary",
                "extractor_version": "0.1.0",
                "feature_path": "derived/child_au_valence/sequence_summary_v1.csv",
                "feature_schema": "sequence_summary_v1",
                "quality_report_path": "quality_reports/PUB_CHILD_AU_VALENCE_summary.json",
                "created_at": "2026-08-06",
                "notes": "sequence-level AU/valence summary features",
            }
        )

    return assets, annotations, features, summary_rows


def append_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]], key: str) -> None:
    existing: dict[str, dict[str, str]] = {}
    if path.exists():
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                if row.get(key):
                    existing[row[key]] = row
    for row in rows:
        existing[row[key]] = row
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(existing.values())


def main() -> int:
    DERIVED.mkdir(parents=True, exist_ok=True)
    QUALITY.mkdir(parents=True, exist_ok=True)

    assets, annotations, features, summary_rows = build_registry()
    if not summary_rows:
        raise RuntimeError("No paired AU/valence sequences found.")

    summary_path = DERIVED / "sequence_summary_v1.csv"
    with summary_path.open("w", encoding="utf-8", newline="") as fh:
        fieldnames = list(summary_rows[0].keys())
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)

    quality_report = {
        "dataset_id": DATASET_ID,
        "sequence_count": len(summary_rows),
        "feature_path": str(summary_path.relative_to(PUBLIC_ROOT)).replace("\\", "/"),
        "frame_count_min": min(int(r["frame_count"]) for r in summary_rows),
        "frame_count_max": max(int(r["frame_count"]) for r in summary_rows),
        "frame_count_mean": sum(int(r["frame_count"]) for r in summary_rows) / len(summary_rows),
    }
    (QUALITY / "PUB_CHILD_AU_VALENCE_summary.json").write_text(json.dumps(quality_report, indent=2), encoding="utf-8")

    append_csv(
        PUBLIC_ROOT / "assets.csv",
        ["asset_id", "dataset_id", "public_subject_id", "media_type", "source_relpath", "split", "width", "height", "fps", "duration_sec", "license_gate", "download_status", "notes"],
        assets,
        "asset_id",
    )
    append_csv(
        PUBLIC_ROOT / "annotations.csv",
        ["asset_id", "label_namespace", "label_name", "label_value", "start_sec", "end_sec", "annotator", "source_annotation", "notes"],
        annotations,
        "asset_id",
    )
    append_csv(
        PUBLIC_ROOT / "feature_manifests.csv",
        ["asset_id", "extractor", "extractor_version", "feature_path", "feature_schema", "quality_report_path", "created_at", "notes"],
        features,
        "asset_id",
    )

    print(json.dumps(quality_report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
