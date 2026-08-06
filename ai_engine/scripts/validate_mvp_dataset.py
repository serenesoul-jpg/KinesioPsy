"""Validate the MVP dataset folder structure and required columns."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = ROOT / "data" / "mvp"

EXPECTED_CSVS: dict[str, list[str]] = {
    "templates/subjects.csv": [
        "subject_id",
        "age",
        "gender",
        "grade",
        "institution_id",
        "experience_level",
        "dominant_hand",
        "consent_status",
    ],
    "templates/sessions.csv": [
        "session_id",
        "subject_id",
        "recorded_at",
        "task_type",
        "site",
        "camera_type",
        "resolution",
        "fps",
        "duration_sec",
        "notes",
    ],
    "templates/phase_annotations.csv": [
        "video_id",
        "start_sec",
        "end_sec",
        "phase",
        "annotator",
        "confidence",
        "notes",
    ],
    "templates/behavior_annotations.csv": [
        "video_id",
        "start_sec",
        "end_sec",
        "behavior_label",
        "intensity",
        "annotator",
        "confidence",
        "notes",
    ],
    "templates/scale_scores.csv": [
        "subject_id",
        "session_id",
        "scale_name",
        "measured_at",
        "anxiety_score",
        "impulse_control_score",
        "frustration_tolerance_score",
        "raw_payload",
    ],
    "templates/expert_ratings.csv": [
        "subject_id",
        "session_id",
        "rater_id",
        "anxiety_level",
        "impulse_control",
        "frustration_tolerance",
        "confidence",
        "notes",
    ],
}


def check_csv(path: Path, required_columns: list[str]) -> list[str]:
    issues: list[str] = []
    if not path.is_file():
        return [f"missing file: {path}"]
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        missing = [col for col in required_columns if col not in header]
        if missing:
            issues.append(f"{path}: missing columns {missing}")
    return issues


def check_json(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing file: {path}"]
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{path}: invalid json ({exc})"]
    return []


def main() -> int:
    issues: list[str] = []
    for rel_path, cols in EXPECTED_CSVS.items():
        issues.extend(check_csv(DATA_ROOT / rel_path, cols))

    issues.extend(check_json(DATA_ROOT / "templates" / "quality_report.json"))

    manifest = DATA_ROOT / "manifests" / "smoke_test_videos.csv"
    if not manifest.is_file():
        issues.append(f"missing file: {manifest}")

    if issues:
        print("MVP dataset validation failed:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("MVP dataset validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
