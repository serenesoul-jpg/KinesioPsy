"""
异步数据库引擎与会话管理。

使用 SQLAlchemy 2.0 异步 API，支持 PostgreSQL（asyncpg）
与 MySQL（aiomysql）驱动，由 DATABASE_URL 决定。
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

# 创建异步引擎；pool_pre_ping 保证连接池健康检测
engine = create_async_engine(
    settings.database_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
)

# 会话工厂：expire_on_commit=False 便于提交后仍可访问 ORM 属性
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    """所有 ORM 模型的声明式基类。"""

    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI 依赖注入：每个请求独立会话，结束后自动关闭。

    用法：async def endpoint(db: AsyncSession = Depends(get_db))
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
