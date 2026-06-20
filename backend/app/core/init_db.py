"""
开发环境数据库初始化。

DEBUG 模式下自动建表，便于本地演示异步流程。
生产环境应使用 Alembic 迁移。
"""

from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.database import Base, engine
from app.core.seed import seed_demo_data
from app.models import (  # noqa: F401 — 确保模型注册到 Base.metadata
    AssessmentTask,
    HealthProfile,
    HTPAssessment,
    Institution,
    ScaleAssessment,
    User,
)


async def init_db(engine_override: AsyncEngine | None = None) -> None:
    """创建全部 ORM 表（若不存在）并写入演示种子数据。"""
    db_engine = engine_override or engine
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_demo_data()
