"""
应用配置模块。

通过 pydantic-settings 从环境变量 / .env 加载配置，
支持 PostgreSQL 与 MySQL 异步连接字符串切换。
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """全局应用配置项。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── 应用基础 ──────────────────────────────────────────
    app_name: str = "SomaMind"
    app_env: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # ── 数据库 ────────────────────────────────────────────
    # 示例：postgresql+asyncpg://user:pass@host:5432/db
    #       mysql+aiomysql://user:pass@host:3306/db
    #       sqlite+aiosqlite:///./data/somamind.db  （本地开发）
    database_url: str = "sqlite+aiosqlite:///./data/somamind.db"
    db_echo: bool = False

    # ── Redis / Celery 消息队列 ───────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_task_default_queue: str = "somamind_assessment"

    # ── 视频上传（模拟 OSS 临时目录）──────────────────────
    temp_upload_dir: str = "./data/uploads"
    # 推理完成后是否删除临时视频（合规：提取骨骼点后销毁原视频）
    delete_video_after_inference: bool = True
    max_upload_size_mb: int = 200

    # Worker 模拟推理各阶段耗时（秒，便于演示进度推送）
    simulate_pose_extraction_seconds: float = 3.0
    simulate_report_generation_seconds: float = 2.0

    # ── 安全与合规 ────────────────────────────────────────
    secret_key: str = "change-me-in-production"
    # 用于敏感字段（手机号、OSS 路径等）的加密占位密钥
    encryption_key: str = "change-me-32-byte-key-for-aes-placeholder"
    access_token_expire_minutes: int = 60 * 24  # 24 小时


@lru_cache
def get_settings() -> Settings:
    """单例获取配置，避免重复解析环境变量。"""
    return Settings()
