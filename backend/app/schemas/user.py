"""用户相关 Schema（骨架）。"""

from pydantic import EmailStr, Field

from app.core.enums import UserRole
from app.schemas.common import SchemaBase, TimestampSchema


class UserBase(SchemaBase):
    email: EmailStr | None = None
    display_name: str | None = Field(None, max_length=64)
    role: UserRole = UserRole.STUDENT
    institution_id: int | None = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)
    phone: str | None = Field(None, description="明文手机号，服务端加密后入库")


class UserResponse(TimestampSchema):
    id: int
    email: EmailStr | None
    display_name: str | None
    role: UserRole
    institution_id: int | None
    is_active: bool
    is_verified: bool
