"""
评测相关实体：AssessmentTask、HTPAssessment、ScaleAssessment。

AssessmentTask 是异步推理流水线的核心调度单元；
HTP 与量表作为独立子实体，供 HealthProfile 外键关联。
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.core.database import Base
from app.core.enums import AssessmentTaskStatus, AssessmentTaskType
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.health_profile import HealthProfile
    from app.models.institution import Institution
    from app.models.user import User

# 兼容 MySQL（无原生 JSONB）与 PostgreSQL
JsonType = JSON().with_variant(JSONB, "postgresql")


class AssessmentTask(Base, TimestampMixin):
    """
    评测任务表。

    状态机：pending → processing → completed / failed
    视频等大文件仅存 OSS 加密路径引用，推理完成后可按策略销毁原视频。
    """

    __tablename__ = "assessment_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="被评测用户 ID",
    )
    institution_id: Mapped[int | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="所属机构 ID",
    )

    task_type: Mapped[AssessmentTaskType] = mapped_column(
        nullable=False,
        default=AssessmentTaskType.MULTIMODAL,
        comment="评测类型",
    )
    status: Mapped[AssessmentTaskStatus] = mapped_column(
        nullable=False,
        default=AssessmentTaskStatus.PENDING,
        index=True,
        comment="任务状态",
    )

    # 视频 OSS 加密路径引用（非明文 URL）
    video_ref_encrypted: Mapped[str | None] = mapped_column(
        String(512), comment="加密视频 OSS 引用"
    )
    # 关联线下课程场次，便于干预前后对比
    session_id: Mapped[str | None] = mapped_column(
        String(64), index=True, comment="线下测评场次 ID"
    )

    error_message: Mapped[str | None] = mapped_column(
        Text, comment="失败原因（内部诊断，对外需过滤敏感信息）"
    )
    progress_percent: Mapped[int] = mapped_column(
        default=0, comment="处理进度 0-100，供 WebSocket 推送"
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), comment="任务完成时间"
    )

    # ── 关系 ──────────────────────────────────────────────
    user: Mapped[User] = relationship(back_populates="assessment_tasks")
    institution: Mapped[Institution | None] = relationship(
        back_populates="assessment_tasks"
    )
    htp_assessment: Mapped[HTPAssessment | None] = relationship(
        back_populates="assessment_task", uselist=False
    )
    scale_assessment: Mapped[ScaleAssessment | None] = relationship(
        back_populates="assessment_task", uselist=False
    )
    health_profiles: Mapped[list[HealthProfile]] = relationship(
        back_populates="latest_assessment_task"
    )


class HTPAssessment(Base, TimestampMixin):
    """房树人（HTP）绘画评测子实体。"""

    __tablename__ = "htp_assessments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_task_id: Mapped[int | None] = mapped_column(
        ForeignKey("assessment_tasks.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
        comment="关联评测任务",
    )

    # 图片 OSS 加密路径
    image_ref_encrypted: Mapped[str | None] = mapped_column(
        String(512), comment="加密 HTP 图片 OSS 引用"
    )
    # AI + 规则引擎分析结果（脱敏后的结构化特征，非原始图像）
    analysis_result: Mapped[dict[str, Any] | None] = mapped_column(
        JsonType, comment="HTP 特征分析结果 JSON"
    )
    score_summary: Mapped[dict[str, Any] | None] = mapped_column(
        JsonType, comment="HTP 各维度得分摘要"
    )

    user: Mapped[User] = relationship(back_populates="htp_assessments")
    assessment_task: Mapped[AssessmentTask | None] = relationship(
        back_populates="htp_assessment"
    )
    health_profile: Mapped[HealthProfile | None] = relationship(
        back_populates="htp_assessment", uselist=False
    )


class ScaleAssessment(Base, TimestampMixin):
    """心理量表评测子实体。"""

    __tablename__ = "scale_assessments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_task_id: Mapped[int | None] = mapped_column(
        ForeignKey("assessment_tasks.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
        comment="关联评测任务",
    )

    scale_code: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="量表编码，如 GAD-7 / PHQ-9"
    )
    scale_name: Mapped[str] = mapped_column(String(128), comment="量表名称")

    # 原始作答加密存储占位 — 对外 API 禁止返回
    responses_encrypted: Mapped[str | None] = mapped_column(
        Text, comment="加密量表原始作答"
    )
    # 结构化计分结果（可对外展示）
    scores: Mapped[dict[str, Any] | None] = mapped_column(
        JsonType, comment="量表各维度计分结果"
    )
    total_score: Mapped[float | None] = mapped_column(comment="量表总分")

    user: Mapped[User] = relationship(back_populates="scale_assessments")
    assessment_task: Mapped[AssessmentTask | None] = relationship(
        back_populates="scale_assessment"
    )
    health_profile: Mapped[HealthProfile | None] = relationship(
        back_populates="scale_assessment", uselist=False
    )
