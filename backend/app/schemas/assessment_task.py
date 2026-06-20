"""
评测任务（AssessmentTask）Schema。

重点覆盖创建请求与状态更新请求/响应，
内置状态机合法性校验占位。
"""

from datetime import datetime

from pydantic import Field, field_validator, model_validator

from app.core.enums import AssessmentTaskStatus, AssessmentTaskType
from app.schemas.common import SchemaBase, TimestampSchema

# 允许的状态转换表（与《实现路径》状态机一致）
ALLOWED_STATUS_TRANSITIONS: dict[AssessmentTaskStatus, set[AssessmentTaskStatus]] = {
    AssessmentTaskStatus.PENDING: {
        AssessmentTaskStatus.PROCESSING,
        AssessmentTaskStatus.FAILED,
    },
    AssessmentTaskStatus.PROCESSING: {
        AssessmentTaskStatus.COMPLETED,
        AssessmentTaskStatus.FAILED,
    },
    AssessmentTaskStatus.COMPLETED: set(),
    AssessmentTaskStatus.FAILED: set(),
}


class AssessmentTaskCreate(SchemaBase):
    """创建评测任务请求体。"""

    user_id: int = Field(..., gt=0, description="被评测用户 ID")
    institution_id: int | None = Field(None, gt=0, description="所属机构 ID")
    task_type: AssessmentTaskType = Field(
        default=AssessmentTaskType.MULTIMODAL,
        description="评测类型：动捕 / HTP / 量表 / 多模态",
    )
    session_id: str | None = Field(
        None, max_length=64, description="线下测评场次 ID"
    )
    # 视频 OSS 路径 — 客户端上传后获得，服务端加密存储
    video_oss_key: str | None = Field(
        None, max_length=512, description="视频 OSS 对象键（服务端加密入库）"
    )


class AssessmentTaskStatusUpdate(SchemaBase):
    """
    更新评测任务状态请求体。

    供消息队列消费者或内部管理接口调用，
    校验目标状态是否为合法下一跳。
    """

    status: AssessmentTaskStatus = Field(..., description="目标状态")
    progress_percent: int | None = Field(
        None, ge=0, le=100, description="处理进度百分比"
    )
    error_message: str | None = Field(
        None, max_length=2000, description="失败原因（仅内部可见）"
    )

    @field_validator("status")
    @classmethod
    def status_must_be_valid_enum(cls, v: AssessmentTaskStatus) -> AssessmentTaskStatus:
        """确保传入值为合法枚举成员。"""
        return v

    def validate_transition(
        self, current_status: AssessmentTaskStatus
    ) -> None:
        """
        校验状态转换是否合法。

        业务 Service 层在持久化前调用；
        非法转换应抛出 InvalidStateTransitionError。
        """
        allowed = ALLOWED_STATUS_TRANSITIONS.get(current_status, set())
        if self.status not in allowed and self.status != current_status:
            from app.core.exceptions import InvalidStateTransitionError

            raise InvalidStateTransitionError(
                current=current_status.value,
                target=self.status.value,
            )


class AssessmentTaskUpdate(SchemaBase):
    """通用任务更新（非状态专用字段）。"""

    progress_percent: int | None = Field(None, ge=0, le=100)
    session_id: str | None = Field(None, max_length=64)

    @model_validator(mode="after")
    def at_least_one_field(self) -> "AssessmentTaskUpdate":
        if self.progress_percent is None and self.session_id is None:
            raise ValueError("至少提供一个可更新字段")
        return self


class AssessmentTaskResponse(TimestampSchema):
    """评测任务详情响应（对外脱敏，不含加密路径明文）。"""

    id: int
    user_id: int
    institution_id: int | None
    task_type: AssessmentTaskType
    status: AssessmentTaskStatus
    session_id: str | None
    progress_percent: int
    completed_at: datetime | None
    # 是否已关联视频（布尔标识，不暴露 OSS 路径）
    has_video: bool = False


class AssessmentTaskListItem(SchemaBase):
    """列表项精简响应。"""

    id: int
    user_id: int
    task_type: AssessmentTaskType
    status: AssessmentTaskStatus
    progress_percent: int
    created_at: datetime


class AssessmentTaskCreateResponse(SchemaBase):
    """创建成功响应，返回任务 ID 供轮询 / WebSocket 订阅。"""

    id: int
    status: AssessmentTaskStatus
    message: str = "评测任务已创建，等待异步处理"


class AssessmentTaskStatusUpdateResponse(SchemaBase):
    """状态更新成功响应。"""

    id: int
    previous_status: AssessmentTaskStatus
    current_status: AssessmentTaskStatus
    progress_percent: int
    updated_at: datetime
