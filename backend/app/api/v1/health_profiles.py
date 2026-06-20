"""
心理健康档案 HTTP 接口（骨架）。
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_health_profile_service
from app.core.exceptions import NotFoundError
from app.models.health_profile import HealthProfile
from app.schemas.health_profile import HealthProfileCreate, HealthProfileResponse

router = APIRouter()


@router.post(
    "",
    response_model=HealthProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建心理健康档案",
)
async def create_health_profile(
    payload: HealthProfileCreate,
    db: AsyncSession = Depends(get_db),
) -> HealthProfileResponse:
    """融合评测完成后写入档案（通常由内部服务调用）。"""
    service = get_health_profile_service(db)
    profile = await service.create_profile(payload)
    return HealthProfileResponse.model_validate(profile)


@router.get(
    "/{profile_id}",
    response_model=HealthProfileResponse,
    summary="查询心理健康档案",
)
async def get_health_profile(
    profile_id: int,
    db: AsyncSession = Depends(get_db),
) -> HealthProfileResponse:
    """按 ID 查询档案详情（需 RBAC 校验，TODO）。"""
    profile = await db.get(HealthProfile, profile_id)
    if profile is None:
        raise NotFoundError("心理健康档案", profile_id)
    return HealthProfileResponse.model_validate(profile)
