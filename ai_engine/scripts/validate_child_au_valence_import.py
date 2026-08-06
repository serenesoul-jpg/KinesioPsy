"""Validate imported Children's AU/Valence public dataset artifacts."""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "data" / "mvp" / "public"
RAW = PUBLIC_ROOT / "raw" / "child_au_valence"
STAGING = PUBLIC_ROOT / "staging" / "child_au_valence"
DERIVED = PUBLIC_ROOT / "derived" / "child_au_valence"
QUALITY = PUBLIC_ROOT / "quality_reports"
DATASET_ID = "PUB_CHILD_AU_VALENCE"
EXPECTED_COUNT = 50


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    issues: list[str] = []

    au_files = sorted((RAW / "AUs").glob("*_aus.csv")) if (RAW / "AUs").is_dir() else []
    val_files = sorted((RAW / "Valences").glob("*_valences.csv")) if (RAW / "Valences").is_dir() else []
    if len(au_files) != EXPECTED_COUNT:
        issues.append(f"expected {EXPECTED_COUNT} AU files, found {len(au_files)}")
    if len(val_files) != EXPECTED_COUNT:
        issues.append(f"expected {EXPECTED_COUNT} Valence files, found {len(val_files)}")

    report_path = STAGING / "download_report.json"
    if not report_path.exists():
        issues.append("missing download_report.json")
    else:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if report.get("paired_sequences") != EXPECTED_COUNT:
            issues.append(f"download_report paired_sequences expected {EXPECTED_COUNT}, got {report.get('paired_sequences')}")
        if report.get("missing_aus"):
            issues.append(f"download_report has missing_aus: {report.get('missing_aus')}")
        if report.get("missing_valences"):
            issues.append(f"download_report has missing_valences: {report.get('missing_valences')}")

    staging_manifest = read_csv(STAGING / "manifest.csv")
    if len(staging_manifest) != EXPECTED_COUNT:
        issues.append(f"staging manifest expected {EXPECTED_COUNT} rows, found {len(staging_manifest)}")

    feature_table = DERIVED / "sequence_summary_v1.csv"
    if not feature_table.exists():
        issues.append("missing derived sequence_summary_v1.csv")
    else:
        feature_rows = read_csv(feature_table)
        if len(feature_rows) != EXPECTED_COUNT:
            issues.append(f"feature table expected {EXPECTED_COUNT} rows, found {len(feature_rows)}")

    quality_report = QUALITY / "PUB_CHILD_AU_VALENCE_summary.json"
    if not quality_report.exists():
        issues.append("missing quality report")
    else:
        quality = json.loads(quality_report.read_text(encoding="utf-8"))
        if quality.get("sequence_count") != EXPECTED_COUNT:
            issues.append(f"quality sequence_count expected {EXPECTED_COUNT}, got {quality.get('sequence_count')}")

    assets = [row for row in read_csv(PUBLIC_ROOT / "assets.csv") if row.get("dataset_id") == DATASET_ID]
    annotations = [row for row in read_csv(PUBLIC_ROOT / "annotations.csv") if row.get("label_namespace") == "child_au_valence"]
    manifests = [row for row in read_csv(PUBLIC_ROOT / "feature_manifests.csv") if row.get("extractor") == "child_au_valence_summary"]
    if len(assets) != EXPECTED_COUNT:
        issues.append(f"public assets expected {EXPECTED_COUNT} rows, found {len(assets)}")
    if len(annotations) != EXPECTED_COUNT:
        issues.append(f"public annotations expected {EXPECTED_COUNT} rows, found {len(annotations)}")
    if len(manifests) != EXPECTED_COUNT:
        issues.append(f"feature manifests expected {EXPECTED_COUNT} rows, found {len(manifests)}")

    if issues:
        print("Child AU/Valence import validation failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("Child AU/Valence import validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
