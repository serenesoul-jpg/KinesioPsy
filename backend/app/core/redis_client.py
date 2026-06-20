"""
Redis 客户端与 Pub/Sub 通道工具。

Worker 进程通过 Redis 发布任务进度事件；
FastAPI WebSocket 服务订阅后将消息推送给前端。
"""

from __future__ import annotations

import json
from typing import Any

import redis

from app.core.config import get_settings

settings = get_settings()

# 同步 Redis 客户端（Worker / 同步上下文）
_sync_redis: redis.Redis | None = None


def get_sync_redis() -> redis.Redis:
    """获取同步 Redis 连接（单例）。"""
    global _sync_redis
    if _sync_redis is None:
        _sync_redis = redis.from_url(settings.redis_url, decode_responses=True)
    return _sync_redis


def task_channel(task_id: int) -> str:
    """任务级 Pub/Sub 通道名。"""
    return f"somamind:task:{task_id}"


def publish_task_event(task_id: int, event: dict[str, Any]) -> None:
    """
    发布任务状态事件到 Redis。

    Args:
        task_id: 评测任务 ID
        event: 事件体，如 status / progress_percent / report_summary
    """
    client = get_sync_redis()
    payload = json.dumps(event, ensure_ascii=False, default=str)
    client.publish(task_channel(task_id), payload)


async def get_async_redis() -> redis.asyncio.Redis:
    """获取异步 Redis 连接（FastAPI WebSocket 订阅用）。"""
    return redis.asyncio.from_url(settings.redis_url, decode_responses=True)
