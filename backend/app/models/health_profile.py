"""
心理健康档案（HealthProfile）实体。

聚合用户长周期心理成长数据，通过外键关联 HTP 与量表评测，
并引用最新 AssessmentTask 以追踪动捕评测结果。
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.database import Base
from app.core.enums import RiskLevel
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.assessment import AssessmentTask, HTPAssessment, ScaleAssessment
    from app.models.institution import Institution
    from app.models.user import User

JsonType = JSON().with_variant(JSONB, "postgresql")


class HealthProfile(Base, TimestampMixin):
    """
    心理健康档案表。

    每个用户在同一机构下可有多条档案记录（按评测批次），
    支持趋势分析与异常预警。
    """

    __tablename__ = "health_profiles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="档案所属用户",
    )
    institution_id: Mapped[int | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="档案归属机构",
    )

    # ── 外键关联：HTP / 量表 / 最新动捕任务 ───────────────
    htp_assessment_id: Mapped[int | None] = mapped_column(
        ForeignKey("htp_assessments.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
        comment="关联 HTP 评测",
    )
    scale_assessment_id: Mapped[int | None] = mapped_column(
        ForeignKey("scale_assessments.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
        comment="关联量表评测",
    )
    latest_assessment_task_id: Mapped[int | None] = mapped_column(
        ForeignKey("assessment_tasks.id", ondelete="SET NULL"),
        nullable=True,
        comment="最近一次评测任务（含动捕）",
    )

    # ── 融合报告与风险指标（脱敏后的结构化数据）────────────
    summary_scores: Mapped[dict[str, Any] | None] = mapped_column(
        JsonType,
        comment="多模态融合心理维度得分，如 anxiety / impulse_control",
    )
    risk_level: Mapped[RiskLevel] = mapped_column(
        nullable=False,
        default=RiskLevel.NORMAL,
        index=True,
        comment="风险等级，驱动预警规则",
    )
    report_summary: Mapped[str | None] = mapped_column(
        Text, comment="综合评估报告摘要（面向授权角色）"
    )
    # 动捕行为指纹特征摘要 — 仅存脱敏坐标系衍生特征，不存原始视频
    motion_features_summary: Mapped[dict[str, Any] | None] = mapped_column(
        JsonType, comment="行为指纹特征摘要（出手速度、犹豫指数等）"
    )

    notes: Mapped[str | None] = mapped_column(
        Text, comment="咨询师 / 教练跟进备注"
    )
    profile_version: Mapped[str] = mapped_column(
        String(16), default="1.0", comment="档案 schema 版本号"
    )

    # ── 关系 ──────────────────────────────────────────────
    user: Mapped[User] = relationship(back_populates="health_profiles")
    institution: Mapped[Institution | None] = relationship(
        back_populates="health_profiles"
    )
    htp_assessment: Mapped[HTPAssessment | None] = relationship(
        back_populates="health_profile"
    )
    scale_assessment: Mapped[ScaleAssessment | None] = relationship(
        back_populates="health_profile"
    )
    latest_assessment_task: Mapped[AssessmentTask | None] = relationship(
        back_populates="health_profiles"
    )
