"""心理健康档案 Schema（骨架）。"""

from typing import Any

from pydantic import Field

from app.core.enums import RiskLevel
from app.schemas.common import SchemaBase, TimestampSchema


class HealthProfileBase(SchemaBase):
    user_id: int = Field(..., gt=0)
    institution_id: int | None = Field(None, gt=0)
    htp_assessment_id: int | None = Field(None, gt=0, description="关联 HTP 评测 ID")
    scale_assessment_id: int | None = Field(None, gt=0, description="关联量表评测 ID")
    latest_assessment_task_id: int | None = Field(
        None, gt=0, description="最近评测任务 ID"
    )


class HealthProfileCreate(HealthProfileBase):
    """创建档案请求 — 通常由融合服务在评测完成后自动触发。"""

    summary_scores: dict[str, Any] | None = None
    risk_level: RiskLevel = RiskLevel.NORMAL
    report_summary: str | None = None
    motion_features_summary: dict[str, Any] | None = None


class HealthProfileResponse(TimestampSchema):
    """档案详情响应（已脱敏，不含加密原始数据）。"""

    id: int
    user_id: int
    institution_id: int | None
    htp_assessment_id: int | None
    scale_assessment_id: int | None
    latest_assessment_task_id: int | None
    summary_scores: dict[str, Any] | None
    risk_level: RiskLevel
    report_summary: str | None
    motion_features_summary: dict[str, Any] | None
    profile_version: str
