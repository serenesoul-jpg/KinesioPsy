"""视频上传与异步评测 Schema。"""

from pydantic import Field

from app.core.enums import AssessmentTaskStatus
from app.schemas.common import SchemaBase


class VideoUploadResponse(SchemaBase):
    """视频上传成功响应。"""

    task_id: int = Field(..., description="评测任务 ID")
    status: AssessmentTaskStatus = Field(..., description="当前任务状态")
    message: str = Field(default="视频已接收，评测任务已进入队列")
    celery_task_id: str = Field(..., description="Celery 异步任务 ID")
    websocket_url: str = Field(
        ...,
        description="WebSocket 订阅地址，用于接收进度推送",
    )
