"""
评测任务 HTTP 接口（骨架）。

提供创建任务与更新状态的 RESTful 端点，
具体鉴权与 RBAC 校验将在后续阶段接入。
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_assessment_task_service, get_db
from app.core.exceptions import NotFoundError
from app.models.assessment import AssessmentTask
from app.schemas.assessment_task import (
    AssessmentTaskCreate,
    AssessmentTaskCreateResponse,
    AssessmentTaskResponse,
    AssessmentTaskStatusUpdate,
    AssessmentTaskStatusUpdateResponse,
)
from app.services.assessment_task_service import AssessmentTaskService

router = APIRouter()


@router.post(
    "",
    response_model=AssessmentTaskCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建评测任务",
)
async def create_assessment_task(
    payload: AssessmentTaskCreate,
    db: AsyncSession = Depends(get_db),
) -> AssessmentTaskCreateResponse:
    """上传视频 / 触发评测后创建异步任务。"""
    service = get_assessment_task_service(db)
    task = await service.create_task(payload)
    return AssessmentTaskCreateResponse(id=task.id, status=task.status)


@router.patch(
    "/{task_id}/status",
    response_model=AssessmentTaskStatusUpdateResponse,
    summary="更新评测任务状态",
)
async def update_assessment_task_status(
    task_id: int,
    payload: AssessmentTaskStatusUpdate,
    db: AsyncSession = Depends(get_db),
) -> AssessmentTaskStatusUpdateResponse:
    """内部 / 队列消费者调用，驱动 pending → processing → completed 状态机。"""
    service: AssessmentTaskService = get_assessment_task_service(db)
    task = await db.get(AssessmentTask, task_id)
    if task is None:
        raise NotFoundError("评测任务", task_id)

    previous_status = task.status
    task = await service.update_status(task, payload)
    return AssessmentTaskStatusUpdateResponse(
        id=task.id,
        previous_status=previous_status,
        current_status=task.status,
        progress_percent=task.progress_percent,
        updated_at=task.updated_at,
    )


@router.get(
    "/{task_id}",
    response_model=AssessmentTaskResponse,
    summary="查询评测任务详情",
)
async def get_assessment_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
) -> AssessmentTaskResponse:
    """查询任务进度与状态（不含加密 OSS 路径）。"""
    task = await db.get(AssessmentTask, task_id)
    if task is None:
        raise NotFoundError("评测任务", task_id)

    return AssessmentTaskResponse(
        id=task.id,
        user_id=task.user_id,
        institution_id=task.institution_id,
        task_type=task.task_type,
        status=task.status,
        session_id=task.session_id,
        progress_percent=task.progress_percent,
        completed_at=task.completed_at,
        has_video=task.video_ref_encrypted is not None,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )
