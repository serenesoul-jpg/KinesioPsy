"""
Celery Worker 消费者：动捕评测异步推理流水线。

模拟流程：
    pending → processing（骨骼点提取）→ processing（报告生成）→ completed

并通过 Redis Pub/Sub 触发 WebSocket 进度推送。
生产环境可替换为 ai_engine.BehaviorFingerprintPipeline 真实推理。
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.core.enums import AssessmentTaskStatus, RiskLevel
from app.core.redis_client import publish_task_event
from app.core.sync_database import get_sync_session
from app.models.assessment import AssessmentTask
from app.models.health_profile import HealthProfile
from app.services.video_storage import VideoStorageService

logger = logging.getLogger(__name__)
settings = get_settings()


def _build_event(
    task_id: int,
    status: str,
    progress_percent: int,
    event_type: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """构造 WebSocket / Redis 统一事件体。"""
    return {
        "type": event_type,
        "task_id": task_id,
        "status": status,
        "progress_percent": progress_percent,
        "payload": payload or {},
    }


def _update_task_in_db(
    task_id: int,
    status: AssessmentTaskStatus,
    progress_percent: int,
    error_message: str | None = None,
) -> None:
    """同步更新评测任务状态（Worker 专用）。"""
    with get_sync_session() as session:
        task = session.get(AssessmentTask, task_id)
        if task is None:
            raise ValueError(f"评测任务不存在: {task_id}")

        task.status = status
        task.progress_percent = progress_percent
        if error_message:
            task.error_message = error_message
        if status == AssessmentTaskStatus.COMPLETED:
            task.completed_at = datetime.now(timezone.utc)
        session.flush()


def _create_mock_health_profile(task_id: int) -> dict[str, Any]:
    """
    模拟生成心理健康档案摘要。

    TODO: 接入 ai_engine 真实行为指纹与 PsychologicalMapper 输出。
    """
    summary_scores = {
        "anxiety_level": 58.0,
        "impulse_control": 72.0,
        "frustration_tolerance": 65.0,
        "self_confidence": 70.0,
        "social_tendency": 68.0,
    }
    motion_features = {
        "hesitation_index": 0.42,
        "peak_speed": 1.85,
        "mean_exposure_area": 0.18,
    }

    with get_sync_session() as session:
        task = session.get(AssessmentTask, task_id)
        if task is None:
            return {}

        profile = HealthProfile(
            user_id=task.user_id,
            institution_id=task.institution_id,
            latest_assessment_task_id=task.id,
            summary_scores=summary_scores,
            motion_features_summary=motion_features,
            risk_level=RiskLevel.ATTENTION,
            report_summary="基于动捕行为指纹的多模态评测已完成（演示数据）。",
        )
        session.add(profile)
        session.flush()

        return {
            "health_profile_id": profile.id,
            "summary_scores": summary_scores,
            "motion_features_summary": motion_features,
            "risk_level": profile.risk_level.value,
        }


def _simulate_pose_extraction(video_path: Path) -> dict[str, Any]:
    """
    模拟 MediaPipe 骨骼点提取（耗时 IO/计算）。

    TODO: 调用 ai_engine.somamind_ai.pipeline.BehaviorFingerprintPipeline
    """
    logger.info("模拟骨骼点提取: %s", video_path.name)
    time.sleep(settings.simulate_pose_extraction_seconds)
    return {
        "num_frames": 250,
        "num_landmarks": 33,
        "fps": 25.0,
        "note": "模拟数据 — 生产环境替换为 BlazePose 推理结果",
    }


def _simulate_report_generation(pose_result: dict[str, Any]) -> dict[str, Any]:
    """模拟心理映射与报告生成。"""
    logger.info("模拟报告生成, frames=%s", pose_result.get("num_frames"))
    time.sleep(settings.simulate_report_generation_seconds)
    return {
        "model_version": "rule-based-v0.1",
        "confidence": 0.72,
        "needs_manual_review": False,
    }


@celery_app.task(
    name="somamind.process_motion_assessment",
    bind=True,
    max_retries=2,
    default_retry_delay=10,
)
def process_motion_assessment(self, task_id: int, video_path: str) -> dict[str, Any]:
    """
    Celery 消费者：处理动捕评测任务。

    Args:
        task_id: AssessmentTask 主键
        video_path: 临时视频绝对路径

    Returns:
        任务完成摘要 dict
    """
    path = Path(video_path)
    storage = VideoStorageService()

    try:
        # ── 1. processing：骨骼点提取 ───────────────────────
        _update_task_in_db(task_id, AssessmentTaskStatus.PROCESSING, 10)
        publish_task_event(
            task_id,
            _build_event(task_id, "processing", 10, "task_progress",
                         {"stage": "pose_extraction"}),
        )

        pose_result = _simulate_pose_extraction(path)

        _update_task_in_db(task_id, AssessmentTaskStatus.PROCESSING, 55)
        publish_task_event(
            task_id,
            _build_event(task_id, "processing", 55, "task_progress",
                         {"stage": "pose_extraction_done", "pose": pose_result}),
        )

        # ── 2. processing：心理映射与报告 ───────────────────
        report_meta = _simulate_report_generation(pose_result)

        _update_task_in_db(task_id, AssessmentTaskStatus.PROCESSING, 85)
        publish_task_event(
            task_id,
            _build_event(task_id, "processing", 85, "task_progress",
                         {"stage": "report_generation"}),
        )

        profile_summary = _create_mock_health_profile(task_id)

        # ── 3. completed ────────────────────────────────────
        _update_task_in_db(task_id, AssessmentTaskStatus.COMPLETED, 100)
        completion_payload = {
            "report": report_meta,
            "health_profile": profile_summary,
            "message": "评测报告已生成",
        }
        publish_task_event(
            task_id,
            _build_event(task_id, "completed", 100, "task_completed", completion_payload),
        )

        logger.info("任务完成 task_id=%s", task_id)
        return {"task_id": task_id, "status": "completed", **completion_payload}

    except Exception as exc:
        logger.exception("任务失败 task_id=%s", task_id)
        _update_task_in_db(
            task_id,
            AssessmentTaskStatus.FAILED,
            0,
            error_message=str(exc),
        )
        publish_task_event(
            task_id,
            _build_event(
                task_id,
                "failed",
                0,
                "task_failed",
                {"error": "推理处理失败，请稍后重试"},
            ),
        )
        raise self.retry(exc=exc) if self.request.retries < self.max_retries else exc

    finally:
        # 合规：骨骼点提取后销毁原始视频
        if settings.delete_video_after_inference and path.is_file():
            storage.delete_file(path)
            logger.info("已删除临时视频 task_id=%s", task_id)


def enqueue_motion_assessment(task_id: int, video_path: str) -> str:
    """
    将评测任务推入 Celery 队列。

    Returns:
        Celery AsyncResult task id
    """
    result = process_motion_assessment.delay(task_id, video_path)
    return result.id
