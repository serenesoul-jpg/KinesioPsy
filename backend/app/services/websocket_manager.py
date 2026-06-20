"""
WebSocket 连接管理与 Redis 事件转发。

FastAPI 进程维护 WebSocket 连接；
Worker 通过 Redis Pub/Sub 跨进程推送任务进度。
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect

from app.core.redis_client import get_async_redis, task_channel

logger = logging.getLogger(__name__)


class AssessmentWebSocketManager:
    """评测任务 WebSocket 连接池。"""

    def __init__(self) -> None:
        # task_id -> set of WebSocket connections
        self._connections: dict[int, set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, task_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.setdefault(task_id, set()).add(websocket)
        logger.info("WebSocket 已连接 task_id=%s", task_id)

    async def disconnect(self, task_id: int, websocket: WebSocket) -> None:
        async with self._lock:
            conns = self._connections.get(task_id)
            if conns and websocket in conns:
                conns.remove(websocket)
            if conns is not None and len(conns) == 0:
                self._connections.pop(task_id, None)
        logger.info("WebSocket 已断开 task_id=%s", task_id)

    async def send_to_task(self, task_id: int, message: dict[str, Any]) -> None:
        """向指定任务的所有 WebSocket 客户端推送消息。"""
        async with self._lock:
            conns = list(self._connections.get(task_id, set()))

        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)

        for ws in dead:
            await self.disconnect(task_id, ws)

    async def listen_redis_and_forward(self, task_id: int, websocket: WebSocket) -> None:
        """
        订阅 Redis 通道并将事件转发至 WebSocket 客户端。

        在 WebSocket 连接生命周期内运行，直到客户端断开。
        """
        redis_client = await get_async_redis()
        pubsub = redis_client.pubsub()
        channel = task_channel(task_id)

        await pubsub.subscribe(channel)
        try:
            while True:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True,
                    timeout=1.0,
                )
                if message and message.get("type") == "message":
                    data = message.get("data")
                    if isinstance(data, str):
                        payload = json.loads(data)
                    else:
                        payload = data
                    await websocket.send_json(payload)

                    # 终态事件后主动关闭连接
                    if payload.get("status") in ("completed", "failed"):
                        break
                await asyncio.sleep(0.05)
        except WebSocketDisconnect:
            pass
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()
            await redis_client.aclose()


# 全局单例，供路由注入
ws_manager = AssessmentWebSocketManager()
