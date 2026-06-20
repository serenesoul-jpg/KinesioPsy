"""
评测任务领域服务（骨架）。

负责评测任务的创建、状态机流转与加密字段写入，
具体推理调度逻辑将在阶段二接入消息队列。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import encrypt_sensitive, hash_video_reference
from app.core.enums import AssessmentTaskStatus
from app.models.assessment import AssessmentTask
from app.schemas.assessment_task import (
    AssessmentTaskCreate,
    AssessmentTaskStatusUpdate,
)


class AssessmentTaskService:
    """评测任务应用服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_task(self, payload: AssessmentTaskCreate) -> AssessmentTask:
        """
        创建评测任务。

        TODO:
        - 校验 user_id / institution_id 存在性
        - 加密 video_oss_key 后写入 video_ref_encrypted
        - 投递消息队列触发异步动捕推理
        """
        task = AssessmentTask(
            user_id=payload.user_id,
            institution_id=payload.institution_id,
            task_type=payload.task_type,
            session_id=payload.session_id,
            video_ref_encrypted=(
                encrypt_sensitive(hash_video_reference(payload.video_oss_key))
                if payload.video_oss_key
                else None
            ),
        )
        self.db.add(task)
        await self.db.flush()
        await self.db.refresh(task)
        return task

    async def update_status(
        self,
        task: AssessmentTask,
        payload: AssessmentTaskStatusUpdate,
    ) -> AssessmentTask:
        """
        更新任务状态（状态机校验）。

        TODO:
        - completed 时写入 completed_at
        - 触发 WebSocket 推送与预警规则
        """
        payload.validate_transition(task.status)
        task.status = payload.status
        if payload.progress_percent is not None:
            task.progress_percent = payload.progress_percent
        if payload.error_message is not None:
            task.error_message = payload.error_message
        if payload.status == AssessmentTaskStatus.COMPLETED:
            from datetime import datetime, timezone

            task.completed_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(task)
        return task
