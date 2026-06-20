"""
同步数据库会话（供 Celery Worker 使用）。

Celery 任务运行在同步上下文，使用独立同步引擎更新任务状态。
"""

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()


def to_sync_database_url(async_url: str) -> str:
    """将异步连接字符串转换为同步驱动 URL。"""
    return (
        async_url.replace("postgresql+asyncpg", "postgresql+psycopg2")
        .replace("mysql+aiomysql", "mysql+pymysql")
        .replace("sqlite+aiosqlite", "sqlite")
    )


sync_engine = create_engine(
    to_sync_database_url(settings.database_url),
    echo=settings.db_echo,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {},
)

SyncSessionLocal = sessionmaker(
    bind=sync_engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@contextmanager
def get_sync_session() -> Generator[Session, None, None]:
    """同步会话上下文管理器，供 Worker 任务使用。"""
    session = SyncSessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
