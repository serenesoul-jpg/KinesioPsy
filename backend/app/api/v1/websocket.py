"""
评测任务 WebSocket 推送接口。

客户端连接后订阅 Redis Pub/Sub，接收 Worker 发布的进度事件。
"""

import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.core.sync_database import get_sync_session
from app.models.assessment import AssessmentTask
from app.services.websocket_manager import ws_manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/assessments/{task_id}")
async def assessment_task_websocket(websocket: WebSocket, task_id: int) -> None:
    """
    WebSocket 订阅评测任务进度。

    消息格式示例：
        {
            "type": "task_progress" | "task_completed" | "task_failed",
            "task_id": 1,
            "status": "processing",
            "progress_percent": 55,
            "payload": { ... }
        }
    """
    # 校验任务是否存在
    with get_sync_session() as session:
        task = session.get(AssessmentTask, task_id)
        if task is None:
            await websocket.close(code=4404)
            return

        snapshot = {
            "task_id": task.id,
            "status": task.status.value,
            "progress_percent": task.progress_percent,
        }

    await ws_manager.connect(task_id, websocket)

    try:
        # 连接后立即推送当前快照
        await websocket.send_json(
            {
                "type": "task_snapshot",
                **snapshot,
                "payload": {"message": "已连接，等待任务进度推送"},
            }
        )

        # 并行：Redis 转发 + 心跳检测
        redis_task = asyncio.create_task(
            ws_manager.listen_redis_and_forward(task_id, websocket)
        )

        while not redis_task.done():
            try:
                # 接收客户端 ping（可选）
                await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
            except WebSocketDisconnect:
                break

        if not redis_task.done():
            redis_task.cancel()

    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(task_id, websocket)
