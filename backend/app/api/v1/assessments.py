"""
视频上传与异步评测 API。

POST /api/v1/assessments/upload_video
    → 保存视频 → 创建 pending 任务 → 推送 Celery 队列
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.enums import AssessmentTaskStatus, AssessmentTaskType
from app.core.exceptions import ValidationError
from app.models.assessment import AssessmentTask
from app.schemas.assessment_upload import VideoUploadResponse
from app.services.video_storage import VideoStorageService
from app.worker.tasks import enqueue_motion_assessment

logger = logging.getLogger(__name__)
router = APIRouter()
storage_service = VideoStorageService()


@router.post(
    "/upload_video",
    response_model=VideoUploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="上传评测视频并创建异步任务",
)
async def upload_assessment_video(
    file: UploadFile = File(..., description="对抗/训练视频（mp4/mov 等）"),
    user_id: int = Form(..., gt=0, description="被评测用户 ID"),
    institution_id: int | None = Form(None, gt=0, description="所属机构 ID"),
    session_id: str | None = Form(None, max_length=64, description="线下场次 ID"),
    db: AsyncSession = Depends(get_db),
) -> VideoUploadResponse:
    """
    接收端侧视频流，模拟写入 OSS，创建 pending 任务并投递消息队列。

    业务流程：
        1. 视频写入临时目录（加密引用入库）
        2. 创建 AssessmentTask（status=pending）
        3. Celery 队列异步推理
        4. 客户端通过 websocket_url 订阅进度
    """
    if not file.content_type or not file.content_type.startswith("video/"):
        # 部分客户端 content_type 为空，仅作软校验
        logger.warning("上传文件 content_type 非 video/*: %s", file.content_type)

    try:
        oss_key, absolute_path = await storage_service.save_upload(file)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc

    task = AssessmentTask(
        user_id=user_id,
        institution_id=institution_id,
        task_type=AssessmentTaskType.MOTION_CAPTURE,
        status=AssessmentTaskStatus.PENDING,
        session_id=session_id,
        video_ref_encrypted=storage_service.encrypt_storage_reference(oss_key),
        progress_percent=0,
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)

    celery_task_id = enqueue_motion_assessment(task.id, str(absolute_path))

    websocket_url = f"/api/v1/ws/assessments/{task.id}"

    logger.info(
        "评测任务已入队 task_id=%s celery_id=%s user_id=%s",
        task.id,
        celery_task_id,
        user_id,
    )

    return VideoUploadResponse(
        task_id=task.id,
        status=task.status,
        celery_task_id=celery_task_id,
        websocket_url=websocket_url,
        message="视频已接收，评测任务已进入队列",
    )
