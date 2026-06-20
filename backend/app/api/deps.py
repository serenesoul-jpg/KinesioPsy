"""
FastAPI 依赖注入模块。

集中管理数据库会话、领域服务实例等可复用依赖。
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db as _get_db
from app.services.assessment_task_service import AssessmentTaskService
from app.services.health_profile_service import HealthProfileService


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """数据库会话依赖（转发 core.database.get_db）。"""
    async for session in _get_db():
        yield session


def get_assessment_task_service(
    db: AsyncSession,
) -> AssessmentTaskService:
    """评测任务服务依赖。"""
    return AssessmentTaskService(db)


def get_health_profile_service(db: AsyncSession) -> HealthProfileService:
    """心理健康档案服务依赖。"""
    return HealthProfileService(db)
