"""
用户（User）实体。

承载 RBAC 权限控制，敏感字段（手机号、真实姓名）
须加密存储，对外 API 返回脱敏值。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.enums import UserRole
from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.assessment import AssessmentTask, HTPAssessment, ScaleAssessment
    from app.models.health_profile import HealthProfile
    from app.models.institution import Institution


class User(Base, TimestampMixin):
    """用户表：学生、家长、教练、咨询师等多角色共用。"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # 登录凭证（邮箱或手机号二选一，均需唯一约束）
    email: Mapped[str | None] = mapped_column(
        String(128), unique=True, nullable=True, comment="邮箱"
    )
    # 手机号加密存储占位 — 写入前调用 encrypt_sensitive()
    phone_encrypted: Mapped[str | None] = mapped_column(
        String(256), unique=True, nullable=True, comment="加密手机号"
    )
    hashed_password: Mapped[str] = mapped_column(
        String(256), nullable=False, comment="bcrypt 哈希密码"
    )

    # 真实姓名加密存储占位
    real_name_encrypted: Mapped[str | None] = mapped_column(
        String(256), comment="加密真实姓名"
    )
    display_name: Mapped[str | None] = mapped_column(
        String(64), comment="对外展示昵称（可脱敏）"
    )

    role: Mapped[UserRole] = mapped_column(
        nullable=False, default=UserRole.STUDENT, comment="RBAC 角色"
    )
    institution_id: Mapped[int | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        comment="所属机构",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="账号是否启用"
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, comment="是否完成实名/家长授权验证"
    )

    # ── 关系 ──────────────────────────────────────────────
    institution: Mapped[Institution | None] = relationship(back_populates="users")
    assessment_tasks: Mapped[list[AssessmentTask]] = relationship(
        back_populates="user"
    )
    health_profiles: Mapped[list[HealthProfile]] = relationship(back_populates="user")
    htp_assessments: Mapped[list[HTPAssessment]] = relationship(back_populates="user")
    scale_assessments: Mapped[list[ScaleAssessment]] = relationship(
        back_populates="user"
    )
