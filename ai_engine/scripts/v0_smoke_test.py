"""Run the V0 single-video smoke test and write a quality report.

This script is intentionally conservative: it records dependency and runtime
blockers instead of treating a partial run as a successful model inference.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _read_video_metadata(video_path: Path) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "path": str(video_path),
        "exists": video_path.is_file(),
        "size_bytes": video_path.stat().st_size if video_path.is_file() else None,
        "size_mb": round(video_path.stat().st_size / 1024 / 1024, 2)
        if video_path.is_file()
        else None,
    }

    if not video_path.is_file():
        return metadata

    if not _has_module("cv2"):
        metadata["metadata_reader"] = "file_stat_only"
        metadata["metadata_error"] = "opencv-python is not installed"
        return metadata

    import cv2

    cap = cv2.VideoCapture(str(video_path))
    metadata["opencv_opened"] = bool(cap.isOpened())
    if not cap.isOpened():
        metadata["metadata_reader"] = "opencv"
        metadata["metadata_error"] = "OpenCV could not open the video"
        cap.release()
        return metadata

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration_sec = frame_count / fps if fps > 0 else 0.0

    metadata.update(
        {
            "metadata_reader": "opencv",
            "fps": fps,
            "frame_count": frame_count,
            "duration_sec": round(duration_sec, 3),
            "width": width,
            "height": height,
            "resolution": f"{width}x{height}" if width and height else None,
        }
    )
    cap.release()
    return metadata


def _run_pipeline(video_path: Path, project_root: Path) -> dict[str, Any]:
    result: dict[str, Any] = {
        "attempted": True,
        "status": "not_started",
        "missing_dependencies": [],
    }

    for module in ("numpy", "cv2", "mediapipe"):
        if not _has_module(module):
            result["missing_dependencies"].append(module)

    if result["missing_dependencies"]:
        result["status"] = "blocked_missing_dependencies"
        return result

    sys.path.insert(0, str(project_root / "ai_engine"))
    try:
        from somamind_ai.pipeline import BehaviorFingerprintPipeline

        pipeline = BehaviorFingerprintPipeline()
        inference = pipeline.run(str(video_path))
        scores = inference.psychological_scores.to_dict()
        result.update(
            {
                "status": "completed",
                "landmark_frames": inference.landmark_stream.num_frames,
                "num_landmarks": inference.landmark_stream.num_landmarks,
                "duration_sec": inference.landmark_stream.duration_sec,
                "motion_features": inference.motion_features.to_dict(),
                "psychological_scores": scores,
                "metadata": inference.metadata,
            }
        )
    except Exception as exc:
        result.update(
            {
                "status": "failed",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "traceback": traceback.format_exc(limit=8),
            }
        )
    return result


def _evaluate_acceptance(video: dict[str, Any], pipeline: dict[str, Any]) -> dict[str, Any]:
    duration = float(video.get("duration_sec") or 0.0)
    fps = float(video.get("fps") or 0.0)
    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)

    smoke_checks = {
        "video_exists": bool(video.get("exists")),
        "video_openable": bool(video.get("opencv_opened")),
        "duration_at_least_10_sec": duration >= 10.0,
        "pipeline_completed": pipeline.get("status") == "completed",
    }
    training_checks = {
        "duration_at_least_30_sec": duration >= 30.0,
        "fps_at_least_25": fps >= 25.0,
        "resolution_at_least_720p": width >= 1280 and height >= 720,
        "has_subject_id": False,
        "has_consent_status": False,
        "has_phase_annotations": False,
        "has_behavior_annotations": False,
        "has_psychological_labels": False,
        "pipeline_completed": pipeline.get("status") == "completed",
    }

    return {
        "smoke_test_only": True,
        "accepted_for_smoke_test": all(smoke_checks.values())
        if pipeline.get("status") == "completed"
        else all(v for k, v in smoke_checks.items() if k != "pipeline_completed"),
        "accepted_for_training": False,
        "smoke_checks": smoke_checks,
        "training_checks": training_checks,
        "rejection_reasons_for_training": [
            name for name, passed in training_checks.items() if not passed
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True, help="Path to the input MP4 video")
    parser.add_argument("--output-dir", required=True, help="Directory for report files")
    args = parser.parse_args()

    video_path = Path(args.video).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    project_root = Path(__file__).resolve().parents[2]
    output_dir.mkdir(parents=True, exist_ok=True)

    deps = {
        "python": sys.executable,
        "numpy": _has_module("numpy"),
        "opencv_python_cv2": _has_module("cv2"),
        "mediapipe": _has_module("mediapipe"),
        "xgboost": _has_module("xgboost"),
        "sklearn": _has_module("sklearn"),
    }
    video = _read_video_metadata(video_path)
    pipeline = _run_pipeline(video_path, project_root)
    acceptance = _evaluate_acceptance(video, pipeline)

    report = {
        "report_version": "v0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_root": str(project_root),
        "input_video": str(video_path),
        "dependency_status": deps,
        "video_metadata": video,
        "pipeline_result": pipeline,
        "acceptance": acceptance,
    }

    report_path = output_dir / "quality_report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    summary_path = output_dir / "run_summary.md"
    summary_path.write_text(
        "\n".join(
            [
                "# V0 Smoke Test Summary",
                "",
                f"- Video: `{video_path}`",
                f"- Report: `{report_path}`",
                f"- Duration: `{video.get('duration_sec')}` sec",
                f"- FPS: `{video.get('fps')}`",
                f"- Resolution: `{video.get('resolution')}`",
                f"- Pipeline status: `{pipeline.get('status')}`",
                f"- Smoke test only: `{acceptance['smoke_test_only']}`",
                f"- Accepted for training: `{acceptance['accepted_for_training']}`",
                "",
                "## Missing Dependencies",
                "",
                ", ".join(pipeline.get("missing_dependencies") or []) or "None",
                "",
            ]
        ),
        encoding="utf-8",
    )

    print(json.dumps({"report_path": str(report_path), **acceptance}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
