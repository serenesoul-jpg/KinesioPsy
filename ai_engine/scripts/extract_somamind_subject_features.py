"""Extract SomaMind subject-level features from train-eligible current MVP videos.

The script is eligibility-aware:
- Reads data/mvp/current/quality_reports/train_eligibility_report.csv.
- Processes only rows with train_eligible=true.
- Safely skips smoke_test_only and blocked samples.
- Writes schema-stable empty outputs when no train-eligible samples exist.

This is the first bridge from current MVP metadata to a subject-level baseline.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
import traceback
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CURRENT = ROOT / "data" / "mvp" / "current"
ELIGIBILITY_PATH = CURRENT / "quality_reports" / "train_eligibility_report.csv"
VIDEOS_PATH = CURRENT / "videos.csv"
SESSIONS_PATH = CURRENT / "sessions.csv"
SUBJECTS_PATH = CURRENT / "subjects.csv"
OUT_DIR = CURRENT / "derived"
FEATURES_CSV = OUT_DIR / "subject_features_v1.csv"
VIDEO_FEATURES_CSV = OUT_DIR / "video_motion_features_v1.csv"
SKIPPED_CSV = OUT_DIR / "feature_extraction_skipped_v1.csv"
REPORT_JSON = OUT_DIR / "subject_feature_extraction_report_v1.json"
REPORT_MD = ROOT / "Document" / "SomaMind_Subject_Feature_Extraction_Report.md"

VIDEO_FEATURE_COLUMNS = [
    "video_id",
    "session_id",
    "subject_id",
    "video_status",
    "duration_sec",
    "fps",
    "frame_count",
    "landmark_frames",
    "mean_speed",
    "peak_speed",
    "hesitation_index",
    "pause_count",
    "pre_action_jitter",
    "mean_pre_action_delay",
    "mean_exposure_area",
    "peak_exposure_area",
    "vulnerable_window_ratio",
    "feature_status",
    "error",
]

SUBJECT_FEATURE_COLUMNS = [
    "subject_id",
    "session_count",
    "video_count",
    "total_duration_sec",
    "total_frame_count",
    "total_landmark_frames",
    "mean_speed_mean",
    "mean_speed_max",
    "peak_speed_max",
    "hesitation_index_mean",
    "pause_count_sum",
    "pre_action_jitter_mean",
    "mean_pre_action_delay_mean",
    "mean_exposure_area_mean",
    "peak_exposure_area_max",
    "vulnerable_window_ratio_mean",
    "feature_version",
]

SKIPPED_COLUMNS = [
    "video_id",
    "session_id",
    "subject_id",
    "status",
    "train_eligible",
    "smoke_test_only",
    "skip_reason",
]


def has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise SystemExit(f"Missing required file: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return [{k: "" if v is None else str(v).strip() for k, v in row.items()} for row in csv.DictReader(fh)]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: row.get(name, "") for name in fieldnames})


def truthy(value: str) -> bool:
    return value.strip().lower() in {"true", "1", "yes", "y"}


def index_by(rows: list[dict[str, str]], key: str) -> dict[str, dict[str, str]]:
    return {row[key]: row for row in rows if row.get(key)}


def as_float(value: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def as_int(value: str) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def resolve_path(path_value: str) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return ROOT / path


def pipeline_dependencies() -> dict[str, bool]:
    return {
        "numpy": has_module("numpy"),
        "cv2": has_module("cv2"),
        "mediapipe": has_module("mediapipe"),
    }


def motion_to_row(video: dict[str, str], subject_id: str, motion: Any, landmark_frames: int) -> dict[str, Any]:
    data = motion.to_dict()
    velocity = data.get("velocity", {})
    hesitation = data.get("hesitation", {})
    exposure = data.get("exposure", {})
    return {
        "video_id": video.get("video_id", ""),
        "session_id": video.get("session_id", ""),
        "subject_id": subject_id,
        "video_status": video.get("status", ""),
        "duration_sec": video.get("duration_sec", ""),
        "fps": video.get("fps", ""),
        "frame_count": video.get("frame_count", ""),
        "landmark_frames": landmark_frames,
        "mean_speed": velocity.get("mean_speed", 0.0),
        "peak_speed": velocity.get("peak_speed", 0.0),
        "hesitation_index": hesitation.get("hesitation_index", 0.0),
        "pause_count": hesitation.get("pause_count", 0),
        "pre_action_jitter": hesitation.get("pre_action_jitter", 0.0),
        "mean_pre_action_delay": hesitation.get("mean_pre_action_delay", 0.0),
        "mean_exposure_area": exposure.get("mean_exposure_area", 0.0),
        "peak_exposure_area": exposure.get("peak_exposure_area", 0.0),
        "vulnerable_window_ratio": exposure.get("vulnerable_window_ratio", 0.0),
        "feature_status": "extracted",
        "error": "",
    }


def aggregate_subject_features(video_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_subject: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in video_rows:
        if row.get("feature_status") == "extracted" and row.get("subject_id"):
            by_subject[str(row["subject_id"])].append(row)

    subject_rows: list[dict[str, Any]] = []
    for subject_id, rows in sorted(by_subject.items()):
        sessions = {str(row["session_id"]) for row in rows if row.get("session_id")}

        def values(name: str) -> list[float]:
            return [as_float(str(row.get(name, ""))) for row in rows]

        subject_rows.append(
            {
                "subject_id": subject_id,
                "session_count": len(sessions),
                "video_count": len(rows),
                "total_duration_sec": sum(values("duration_sec")),
                "total_frame_count": sum(as_int(str(row.get("frame_count", ""))) for row in rows),
                "total_landmark_frames": sum(as_int(str(row.get("landmark_frames", ""))) for row in rows),
                "mean_speed_mean": mean(values("mean_speed")),
                "mean_speed_max": max(values("mean_speed")),
                "peak_speed_max": max(values("peak_speed")),
                "hesitation_index_mean": mean(values("hesitation_index")),
                "pause_count_sum": sum(as_int(str(row.get("pause_count", ""))) for row in rows),
                "pre_action_jitter_mean": mean(values("pre_action_jitter")),
                "mean_pre_action_delay_mean": mean(values("mean_pre_action_delay")),
                "mean_exposure_area_mean": mean(values("mean_exposure_area")),
                "peak_exposure_area_max": max(values("peak_exposure_area")),
                "vulnerable_window_ratio_mean": mean(values("vulnerable_window_ratio")),
                "feature_version": "subject_features_v1",
            }
        )
    return subject_rows


def main() -> int:
    videos = read_csv(VIDEOS_PATH)
    sessions = read_csv(SESSIONS_PATH)
    subjects = read_csv(SUBJECTS_PATH)
    eligibility = read_csv(ELIGIBILITY_PATH)

    video_by_id = index_by(videos, "video_id")
    session_by_id = index_by(sessions, "session_id")
    _subject_by_id = index_by(subjects, "subject_id")
    eligibility_by_video = index_by(eligibility, "video_id")

    deps = pipeline_dependencies()
    eligible_rows = [row for row in eligibility if truthy(row.get("train_eligible", ""))]
    skipped_rows: list[dict[str, Any]] = []
    video_feature_rows: list[dict[str, Any]] = []
    errors: list[str] = []

    for row in eligibility:
        video_id = row.get("video_id", "")
        if truthy(row.get("train_eligible", "")):
            continue
        reasons = row.get("reasons", "") or "not_train_eligible"
        if truthy(row.get("smoke_test_only", "")):
            reasons = f"smoke_test_only;{reasons}"
        skipped_rows.append(
            {
                "video_id": video_id,
                "session_id": row.get("session_id", ""),
                "subject_id": row.get("subject_id", ""),
                "status": row.get("status", ""),
                "train_eligible": row.get("train_eligible", ""),
                "smoke_test_only": row.get("smoke_test_only", ""),
                "skip_reason": reasons,
            }
        )

    if eligible_rows:
        missing_deps = [name for name, ok in deps.items() if not ok]
        if missing_deps:
            raise SystemExit(f"Cannot process train-eligible videos; missing dependencies: {missing_deps}")

        sys.path.insert(0, str(ROOT / "ai_engine"))
        from somamind_ai.pipeline import BehaviorFingerprintPipeline

        pipeline = BehaviorFingerprintPipeline()
        for row in eligible_rows:
            video_id = row.get("video_id", "")
            video = video_by_id.get(video_id)
            if not video:
                errors.append(f"eligible video {video_id}: missing videos.csv row")
                continue
            session = session_by_id.get(video.get("session_id", ""), {})
            subject_id = row.get("subject_id") or session.get("subject_id", "")
            video_path = resolve_path(video.get("video_path", ""))
            if not video_path.exists():
                errors.append(f"eligible video {video_id}: video_path does not exist: {video_path}")
                video_feature_rows.append(
                    {
                        "video_id": video_id,
                        "session_id": video.get("session_id", ""),
                        "subject_id": subject_id,
                        "video_status": video.get("status", ""),
                        "feature_status": "failed",
                        "error": "video_path_missing",
                    }
                )
                continue
            try:
                result = pipeline.run(str(video_path))
                video_feature_rows.append(
                    motion_to_row(video, subject_id, result.motion_features, result.landmark_stream.num_frames)
                )
            except Exception as exc:  # pragma: no cover - runtime extraction guard
                errors.append(f"eligible video {video_id}: feature extraction failed: {exc}")
                video_feature_rows.append(
                    {
                        "video_id": video_id,
                        "session_id": video.get("session_id", ""),
                        "subject_id": subject_id,
                        "video_status": video.get("status", ""),
                        "duration_sec": video.get("duration_sec", ""),
                        "fps": video.get("fps", ""),
                        "frame_count": video.get("frame_count", ""),
                        "feature_status": "failed",
                        "error": f"{type(exc).__name__}: {exc}; {traceback.format_exc(limit=3)}",
                    }
                )

    subject_feature_rows = aggregate_subject_features(video_feature_rows)

    write_csv(VIDEO_FEATURES_CSV, VIDEO_FEATURE_COLUMNS, video_feature_rows)
    write_csv(FEATURES_CSV, SUBJECT_FEATURE_COLUMNS, subject_feature_rows)
    write_csv(SKIPPED_CSV, SKIPPED_COLUMNS, skipped_rows)

    report = {
        "dataset_id": "SOMAMIND_CURRENT_MVP",
        "feature_version": "subject_features_v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "eligibility_path": str(ELIGIBILITY_PATH.relative_to(ROOT)).replace("\\", "/"),
        "video_count": len(videos),
        "eligibility_count": len(eligibility),
        "train_eligible_video_count": len(eligible_rows),
        "processed_video_count": len([row for row in video_feature_rows if row.get("feature_status") == "extracted"]),
        "failed_video_count": len([row for row in video_feature_rows if row.get("feature_status") == "failed"]),
        "skipped_video_count": len(skipped_rows),
        "subject_feature_count": len(subject_feature_rows),
        "dependency_status": deps,
        "errors": errors,
        "artifacts": {
            "subject_features": str(FEATURES_CSV.relative_to(ROOT)).replace("\\", "/"),
            "video_motion_features": str(VIDEO_FEATURES_CSV.relative_to(ROOT)).replace("\\", "/"),
            "skipped": str(SKIPPED_CSV.relative_to(ROOT)).replace("\\", "/"),
            "markdown_report": str(REPORT_MD.relative_to(ROOT)).replace("\\", "/"),
        },
        "notes": [
            "Only train_eligible=true videos are processed.",
            "Smoke-test-only videos are skipped and never used for subject-level training.",
            "Empty feature tables are valid while no SomaMind train-eligible samples exist.",
        ],
    }
    REPORT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    error_lines = "\n".join(f"- {item}" for item in errors) if errors else "- None"
    skipped_lines = "\n".join(
        f"| {row['video_id']} | {row['status']} | {row['train_eligible']} | {row['smoke_test_only']} | {row['skip_reason']} |"
        for row in skipped_rows
    ) or "|  |  |  |  |  |"
    REPORT_MD.write_text(
        f"""# SomaMind Subject Feature Extraction Report

## Summary

- Dataset: `SOMAMIND_CURRENT_MVP`
- Feature version: `subject_features_v1`
- Videos in registry: {len(videos)}
- Train-eligible videos: {len(eligible_rows)}
- Processed videos: {report['processed_video_count']}
- Skipped videos: {len(skipped_rows)}
- Failed videos: {report['failed_video_count']}
- Subject feature rows: {len(subject_feature_rows)}

## Eligibility Behavior

The script reads `data/mvp/current/quality_reports/train_eligibility_report.csv` and processes only `train_eligible=true` videos. Smoke-test-only samples are explicitly skipped.

## Skipped Videos

| video_id | status | train_eligible | smoke_test_only | skip_reason |
|---|---|---|---|---|
{skipped_lines}

## Errors

{error_lines}

## Artifacts

- Subject features: `data/mvp/current/derived/subject_features_v1.csv`
- Video motion features: `data/mvp/current/derived/video_motion_features_v1.csv`
- Skipped samples: `data/mvp/current/derived/feature_extraction_skipped_v1.csv`
- JSON report: `data/mvp/current/derived/subject_feature_extraction_report_v1.json`
""",
        encoding="utf-8",
    )

    if errors:
        print("SomaMind subject feature extraction completed with errors:")
        for error in errors:
            print(f"- {error}")
        return 1

    print("SomaMind subject feature extraction completed.")
    print(f"Processed videos: {report['processed_video_count']}")
    print(f"Skipped videos: {len(skipped_rows)}")
    print(f"Subject feature rows: {len(subject_feature_rows)}")
    print(f"Subject features: {FEATURES_CSV.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
