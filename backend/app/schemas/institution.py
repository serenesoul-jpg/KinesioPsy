"""机构相关 Schema（骨架）。"""

from pydantic import Field

from app.core.enums import InstitutionType
from app.schemas.common import SchemaBase, TimestampSchema


class InstitutionBase(SchemaBase):
    name: str = Field(..., max_length=128)
    code: str = Field(..., max_length=64)
    institution_type: InstitutionType = InstitutionType.SCHOOL
    parent_id: int | None = None
    address: str | None = Field(None, max_length=256)
    description: str | None = None


class InstitutionCreate(InstitutionBase):
    contact_phone: str | None = Field(None, description="明文电话，服务端加密后入库")


class InstitutionResponse(TimestampSchema):
    id: int
    name: str
    code: str
    institution_type: InstitutionType
    parent_id: int | None
    is_active: bool
