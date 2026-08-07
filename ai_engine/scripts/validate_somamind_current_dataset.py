"""Validate SomaMind current MVP dataset for subject-level baseline readiness.

This validator is stricter than validate_mvp_dataset.py. It checks schema,
foreign-key consistency, annotation time bounds, psychological label presence,
quality report completeness, and subject-level split leakage risk.

Smoke-test-only videos are allowed to exist without labels, but they are marked as
not train-eligible.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CURRENT = ROOT / "data" / "mvp" / "current"
REPORT_JSON = CURRENT / "quality_reports" / "current_dataset_validation_report.json"
ELIGIBILITY_CSV = CURRENT / "quality_reports" / "train_eligibility_report.csv"
REPORT_MD = ROOT / "Document" / "SomaMind_Current_Dataset_Validation_Report.md"

REQUIRED_COLUMNS: dict[str, list[str]] = {
    "subjects.csv": [
        "subject_id",
        "age",
        "gender",
        "grade",
        "institution_id",
        "experience_level",
        "dominant_hand",
        "consent_status",
    ],
    "sessions.csv": [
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
    "videos.csv": [
        "video_id",
        "session_id",
        "video_path",
        "status",
        "width",
        "height",
        "resolution",
        "fps",
        "frame_count",
        "duration_sec",
        "size_mb",
        "quality_report_path",
        "notes",
    ],
    "phase_annotations.csv": [
        "video_id",
        "start_sec",
        "end_sec",
        "phase",
        "annotator",
        "confidence",
        "notes",
    ],
    "behavior_annotations.csv": [
        "video_id",
        "start_sec",
        "end_sec",
        "behavior_label",
        "intensity",
        "annotator",
        "confidence",
        "notes",
    ],
    "scale_scores.csv": [
        "subject_id",
        "session_id",
        "scale_name",
        "measured_at",
        "anxiety_score",
        "impulse_control_score",
        "frustration_tolerance_score",
        "raw_payload",
    ],
    "expert_ratings.csv": [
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

TRAIN_READY_STATUSES = {
    "train_eligible",
    "training_ready",
    "accepted_for_training",
    "ready_for_training",
    "current_train",
}
SMOKE_STATUSES = {"smoke_test_only", "smoke", "pipeline_smoke_test"}
VALID_CONSENT = {"approved", "consented", "yes", "true", "signed", "guardian_consented"}


def read_csv(name: str, errors: list[str]) -> tuple[list[dict[str, str]], list[str]]:
    path = CURRENT / name
    if not path.exists():
        errors.append(f"missing required file: data/mvp/current/{name}")
        return [], []
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        missing = [col for col in REQUIRED_COLUMNS[name] if col not in header]
        if missing:
            errors.append(f"{name}: missing required columns {missing}")
        rows = [normalize_row(row) for row in reader]
    return rows, header


def normalize_row(row: dict[str, Any]) -> dict[str, str]:
    return {str(key): "" if value is None else str(value).strip() for key, value in row.items()}


def as_float(value: str, context: str, errors: list[str]) -> float | None:
    if value == "":
        errors.append(f"{context}: missing numeric value")
        return None
    try:
        return float(value)
    except ValueError:
        errors.append(f"{context}: invalid numeric value {value!r}")
        return None


def load_quality_report(path_value: str, video_id: str, errors: list[str], warnings: list[str]) -> dict[str, Any] | None:
    if not path_value:
        errors.append(f"video {video_id}: missing quality_report_path")
        return None
    path = Path(path_value)
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        errors.append(f"video {video_id}: missing quality report {path_value}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"video {video_id}: invalid quality report JSON ({exc})")
        return None
    if data.get("video_id") and str(data.get("video_id")) != video_id:
        warnings.append(f"video {video_id}: quality report video_id is {data.get('video_id')!r}")
    return data


def require_unique(rows: list[dict[str, str]], key: str, file_name: str, errors: list[str]) -> None:
    seen: set[str] = set()
    for idx, row in enumerate(rows, start=2):
        value = row.get(key, "")
        if not value:
            errors.append(f"{file_name}:{idx}: missing {key}")
            continue
        if value in seen:
            errors.append(f"{file_name}:{idx}: duplicate {key}={value}")
        seen.add(value)


def index_by(rows: list[dict[str, str]], key: str) -> dict[str, dict[str, str]]:
    return {row[key]: row for row in rows if row.get(key)}


def rows_by(rows: list[dict[str, str]], key: str) -> dict[str, list[dict[str, str]]]:
    out: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        out[row.get(key, "")].append(row)
    return out


def check_annotation_times(
    rows: list[dict[str, str]],
    file_name: str,
    video_by_id: dict[str, dict[str, str]],
    errors: list[str],
) -> None:
    for line_no, row in enumerate(rows, start=2):
        video_id = row.get("video_id", "")
        if not video_id:
            errors.append(f"{file_name}:{line_no}: missing video_id")
            continue
        if video_id not in video_by_id:
            errors.append(f"{file_name}:{line_no}: unknown video_id={video_id}")
            continue
        start = as_float(row.get("start_sec", ""), f"{file_name}:{line_no} start_sec", errors)
        end = as_float(row.get("end_sec", ""), f"{file_name}:{line_no} end_sec", errors)
        duration = as_float(video_by_id[video_id].get("duration_sec", ""), f"videos.csv {video_id} duration_sec", errors)
        if start is None or end is None or duration is None:
            continue
        if start < 0:
            errors.append(f"{file_name}:{line_no}: start_sec < 0")
        if end <= start:
            errors.append(f"{file_name}:{line_no}: end_sec must be greater than start_sec")
        if end > duration + 0.05:
            errors.append(f"{file_name}:{line_no}: end_sec {end} exceeds video duration {duration}")
        confidence = row.get("confidence", "")
        if confidence:
            conf = as_float(confidence, f"{file_name}:{line_no} confidence", errors)
            if conf is not None and not 0 <= conf <= 1:
                errors.append(f"{file_name}:{line_no}: confidence must be in [0, 1]")


def label_sessions(scale_rows: list[dict[str, str]], expert_rows: list[dict[str, str]]) -> set[str]:
    sessions = {row["session_id"] for row in scale_rows if row.get("session_id")}
    sessions.update(row["session_id"] for row in expert_rows if row.get("session_id"))
    return sessions


def check_split_leakage(
    subjects: list[dict[str, str]],
    sessions: list[dict[str, str]],
    videos: list[dict[str, str]],
    errors: list[str],
    warnings: list[str],
) -> None:
    subject_splits: dict[str, set[str]] = defaultdict(set)
    session_by_id = index_by(sessions, "session_id")
    for row in sessions:
        split = row.get("split", "") or row.get("dataset_split", "")
        if split and row.get("subject_id"):
            subject_splits[row["subject_id"]].add(split)
    for row in videos:
        split = row.get("split", "") or row.get("dataset_split", "")
        session = session_by_id.get(row.get("session_id", ""))
        if split and session and session.get("subject_id"):
            subject_splits[session["subject_id"]].add(split)
    for subject_id, splits in subject_splits.items():
        if len(splits) > 1:
            errors.append(f"subject_id={subject_id}: appears in multiple splits {sorted(splits)}")
    if not subject_splits:
        warnings.append("No split column found yet; subject-level leakage check will become active once split/dataset_split is added.")


def quality_acceptance(report: dict[str, Any] | None) -> tuple[bool, list[str]]:
    if report is None:
        return False, ["missing_quality_report"]
    acceptance = report.get("acceptance", {}) if isinstance(report, dict) else {}
    accepted = bool(acceptance.get("accepted_for_training", False))
    reasons = acceptance.get("rejection_reasons_for_training", [])
    if isinstance(reasons, list):
        return accepted, [str(item) for item in reasons]
    return accepted, [str(reasons)] if reasons else []


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    tables: dict[str, list[dict[str, str]]] = {}
    headers: dict[str, list[str]] = {}
    for name in REQUIRED_COLUMNS:
        rows, header = read_csv(name, errors)
        tables[name] = rows
        headers[name] = header

    subjects = tables["subjects.csv"]
    sessions = tables["sessions.csv"]
    videos = tables["videos.csv"]
    phases = tables["phase_annotations.csv"]
    behaviors = tables["behavior_annotations.csv"]
    scales = tables["scale_scores.csv"]
    experts = tables["expert_ratings.csv"]

    require_unique(subjects, "subject_id", "subjects.csv", errors)
    require_unique(sessions, "session_id", "sessions.csv", errors)
    require_unique(videos, "video_id", "videos.csv", errors)

    subject_by_id = index_by(subjects, "subject_id")
    session_by_id = index_by(sessions, "session_id")
    video_by_id = index_by(videos, "video_id")
    phases_by_video = rows_by(phases, "video_id")
    behaviors_by_video = rows_by(behaviors, "video_id")
    sessions_with_labels = label_sessions(scales, experts)

    for line_no, session in enumerate(sessions, start=2):
        subject_id = session.get("subject_id", "")
        if subject_id and subject_id not in subject_by_id:
            errors.append(f"sessions.csv:{line_no}: unknown subject_id={subject_id}")
        for field in ["fps", "duration_sec"]:
            if session.get(field):
                value = as_float(session[field], f"sessions.csv:{line_no} {field}", errors)
                if value is not None and value <= 0:
                    errors.append(f"sessions.csv:{line_no}: {field} must be positive")

    for line_no, video in enumerate(videos, start=2):
        video_id = video.get("video_id", "")
        session_id = video.get("session_id", "")
        if session_id not in session_by_id:
            errors.append(f"videos.csv:{line_no}: unknown session_id={session_id}")
        for field in ["width", "height", "fps", "frame_count", "duration_sec", "size_mb"]:
            value = as_float(video.get(field, ""), f"videos.csv:{line_no} {field}", errors)
            if value is not None and value <= 0:
                errors.append(f"videos.csv:{line_no}: {field} must be positive")

    for name, rows in [("scale_scores.csv", scales), ("expert_ratings.csv", experts)]:
        for line_no, row in enumerate(rows, start=2):
            subject_id = row.get("subject_id", "")
            session_id = row.get("session_id", "")
            if subject_id and subject_id not in subject_by_id:
                errors.append(f"{name}:{line_no}: unknown subject_id={subject_id}")
            if session_id and session_id not in session_by_id:
                errors.append(f"{name}:{line_no}: unknown session_id={session_id}")
            if subject_id and session_id and session_id in session_by_id:
                linked_subject = session_by_id[session_id].get("subject_id", "")
                if linked_subject and linked_subject != subject_id:
                    errors.append(f"{name}:{line_no}: subject_id={subject_id} does not match session subject_id={linked_subject}")

    check_annotation_times(phases, "phase_annotations.csv", video_by_id, errors)
    check_annotation_times(behaviors, "behavior_annotations.csv", video_by_id, errors)
    check_split_leakage(subjects, sessions, videos, errors, warnings)

    quality_reports: dict[str, dict[str, Any] | None] = {}
    for video in videos:
        video_id = video.get("video_id", "")
        quality_reports[video_id] = load_quality_report(video.get("quality_report_path", ""), video_id, errors, warnings)

    eligibility_rows: list[dict[str, Any]] = []
    train_eligible_count = 0
    smoke_only_count = 0
    blocked_count = 0

    for video in videos:
        video_id = video.get("video_id", "")
        session_id = video.get("session_id", "")
        session = session_by_id.get(session_id, {})
        subject_id = session.get("subject_id", "")
        subject = subject_by_id.get(subject_id, {})
        status = video.get("status", "").lower()
        report = quality_reports.get(video_id)
        report_accepted, report_reasons = quality_acceptance(report)

        reasons: list[str] = []
        if status in SMOKE_STATUSES:
            reasons.append("video_status_is_smoke_test_only")
        if not subject_id:
            reasons.append("missing_subject_id")
        elif subject_id not in subject_by_id:
            reasons.append("subject_id_not_registered")
        consent = subject.get("consent_status", "").lower() if subject else ""
        if subject_id and consent not in VALID_CONSENT:
            reasons.append("missing_or_unapproved_consent")
        if not phases_by_video.get(video_id):
            reasons.append("missing_phase_annotations")
        if not behaviors_by_video.get(video_id):
            reasons.append("missing_behavior_annotations")
        if session_id not in sessions_with_labels:
            reasons.append("missing_psychological_labels")
        if report is None:
            reasons.append("missing_quality_report")
        elif not report_accepted:
            reasons.extend(f"quality_reject:{reason}" for reason in report_reasons)

        explicitly_train_ready = status in TRAIN_READY_STATUSES or report_accepted
        train_eligible = explicitly_train_ready and not reasons
        if train_eligible:
            train_eligible_count += 1
        elif status in SMOKE_STATUSES:
            smoke_only_count += 1
        else:
            blocked_count += 1

        eligibility_rows.append({
            "video_id": video_id,
            "session_id": session_id,
            "subject_id": subject_id,
            "status": video.get("status", ""),
            "train_eligible": str(train_eligible).lower(),
            "smoke_test_only": str(status in SMOKE_STATUSES).lower(),
            "reasons": ";".join(sorted(set(reasons))),
        })

    if train_eligible_count == 0:
        warnings.append("No train-eligible SomaMind samples yet; current dataset can validate pipeline only.")
    if videos and len({row.get("session_id", "") for row in videos}) != len(videos):
        warnings.append("Some sessions have multiple videos; subject-level aggregation should handle multi-video sessions.")

    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with ELIGIBILITY_CSV.open("w", encoding="utf-8", newline="") as fh:
        fieldnames = ["video_id", "session_id", "subject_id", "status", "train_eligible", "smoke_test_only", "reasons"]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(eligibility_rows)

    summary = {
        "dataset_id": "SOMAMIND_CURRENT_MVP",
        "status": "failed" if errors else "passed_with_warnings" if warnings else "passed",
        "table_counts": {name: len(rows) for name, rows in tables.items()},
        "video_count": len(videos),
        "subject_count": len(subjects),
        "session_count": len(sessions),
        "train_eligible_video_count": train_eligible_count,
        "smoke_test_only_video_count": smoke_only_count,
        "blocked_video_count": blocked_count,
        "errors": errors,
        "warnings": warnings,
        "artifacts": {
            "eligibility_csv": str(ELIGIBILITY_CSV.relative_to(ROOT)).replace("\\", "/"),
            "markdown_report": str(REPORT_MD.relative_to(ROOT)).replace("\\", "/"),
        },
    }
    REPORT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    issue_lines = "\n".join(f"- {item}" for item in errors) if errors else "- None"
    warning_lines = "\n".join(f"- {item}" for item in warnings) if warnings else "- None"
    eligibility_lines = "\n".join(
        f"| {row['video_id']} | {row['session_id']} | {row['subject_id']} | {row['status']} | {row['train_eligible']} | {row['smoke_test_only']} | {row['reasons']} |"
        for row in eligibility_rows
    ) or "|  |  |  |  |  |  |  |"
    REPORT_MD.write_text(
        f"""# SomaMind Current Dataset Validation Report

## Summary

- Dataset: `SOMAMIND_CURRENT_MVP`
- Status: `{summary['status']}`
- Subjects: {len(subjects)}
- Sessions: {len(sessions)}
- Videos: {len(videos)}
- Train-eligible videos: {train_eligible_count}
- Smoke-test-only videos: {smoke_only_count}
- Blocked videos: {blocked_count}

## Errors

{issue_lines}

## Warnings

{warning_lines}

## Train Eligibility

| video_id | session_id | subject_id | status | train_eligible | smoke_test_only | reasons |
|---|---|---|---|---|---|---|
{eligibility_lines}

## Validation Scope

- Schema checks for all current MVP CSV files.
- Foreign-key checks across subjects, sessions, videos, labels, and annotations.
- Annotation time-bound checks against video duration.
- Quality report existence and `accepted_for_training` checks.
- Subject-level split leakage check when `split` or `dataset_split` columns are present.

## Artifacts

- JSON report: `data/mvp/current/quality_reports/current_dataset_validation_report.json`
- Eligibility CSV: `data/mvp/current/quality_reports/train_eligibility_report.csv`
""",
        encoding="utf-8",
    )

    if errors:
        print("SomaMind current dataset validation failed:")
        for error in errors:
            print(f"- {error}")
        print(f"Report: {REPORT_JSON.relative_to(ROOT)}")
        return 1

    print("SomaMind current dataset validation passed.")
    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"- {warning}")
    print(f"Report: {REPORT_JSON.relative_to(ROOT)}")
    print(f"Eligibility: {ELIGIBILITY_CSV.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
