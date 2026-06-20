"""
机构（Institution）实体。

支持学校 / 社区 / 培训机构等多层级组织架构，
用户、评测任务、心理档案均归属某一机构。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import InstitutionType
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.assessment import AssessmentTask
    from app.models.health_profile import HealthProfile
    from app.models.user import User


class Institution(Base, TimestampMixin):
    """机构表：多租户数据隔离的基础单元。"""

    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="机构名称")
    code: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, comment="机构唯一编码"
    )
    institution_type: Mapped[InstitutionType] = mapped_column(
        nullable=False, default=InstitutionType.SCHOOL, comment="机构类型"
    )
    # 支持教育局 → 学校 → 班级 等多级树形结构
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        comment="上级机构 ID",
    )
    address: Mapped[str | None] = mapped_column(String(256), comment="机构地址")
    contact_phone: Mapped[str | None] = mapped_column(
        String(128), comment="联系电话（加密存储占位）"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="是否启用"
    )
    description: Mapped[str | None] = mapped_column(Text, comment="机构描述")

    # ── 关系 ──────────────────────────────────────────────
    parent: Mapped[Institution | None] = relationship(
        remote_side="Institution.id", back_populates="children"
    )
    children: Mapped[list[Institution]] = relationship(back_populates="parent")
    users: Mapped[list[User]] = relationship(back_populates="institution")
    assessment_tasks: Mapped[list[AssessmentTask]] = relationship(
        back_populates="institution"
    )
    health_profiles: Mapped[list[HealthProfile]] = relationship(
        back_populates="institution"
    )
