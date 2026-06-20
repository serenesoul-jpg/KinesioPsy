"""通用 Schema 基类与分页响应。"""

from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class SchemaBase(BaseModel):
    """所有 Schema 的基类，开启 ORM 模式以便 from_attributes 映射。"""

    model_config = ConfigDict(from_attributes=True)


class TimestampSchema(SchemaBase):
    """带时间戳的响应基类。"""

    created_at: datetime
    updated_at: datetime


class PaginatedResponse(SchemaBase, Generic[T]):
    """分页列表统一响应结构。"""

    items: list[T]
    total: int
    page: int
    page_size: int


class ErrorResponse(SchemaBase):
    """全局异常处理器返回的标准错误体。"""

    code: str
    message: str
    details: dict | None = None
