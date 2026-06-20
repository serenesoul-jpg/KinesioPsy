"""
API v1 路由聚合。

将所有子模块路由挂载到统一前缀 /api/v1 下。
"""

from fastapi import APIRouter

from app.api.v1 import assessment_tasks, assessments, health_profiles, websocket

api_router = APIRouter()

api_router.include_router(
    assessments.router,
    prefix="/assessments",
    tags=["评测上传"],
)
api_router.include_router(
    assessment_tasks.router,
    prefix="/assessment-tasks",
    tags=["评测任务"],
)
api_router.include_router(
    health_profiles.router,
    prefix="/health-profiles",
    tags=["心理健康档案"],
)
api_router.include_router(
    websocket.router,
    prefix="/ws",
    tags=["WebSocket"],
)
