"""
统一异常体系。

业务层抛出 AppException 子类，由 main.py 注册的全局处理器
转换为标准化 JSON 响应，避免敏感信息泄露。
"""

from typing import Any


class AppException(Exception):
    """应用基础异常，所有业务异常均应继承此类。"""

    def __init__(
        self,
        message: str,
        code: str = "APP_ERROR",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


class NotFoundError(AppException):
    """资源不存在（404）。"""

    def __init__(self, resource: str, identifier: Any) -> None:
        super().__init__(
            message=f"{resource} 不存在",
            code="NOT_FOUND",
            status_code=404,
            details={"resource": resource, "id": str(identifier)},
        )


class ValidationError(AppException):
    """业务校验失败（422）。"""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=422,
            details=details,
        )


class PermissionDeniedError(AppException):
    """权限不足（403）。"""

    def __init__(self, message: str = "无权访问该资源") -> None:
        super().__init__(
            message=message,
            code="PERMISSION_DENIED",
            status_code=403,
        )


class InvalidStateTransitionError(AppException):
    """评测任务状态机非法跳转（409）。"""

    def __init__(self, current: str, target: str) -> None:
        super().__init__(
            message=f"不允许从 {current} 转换到 {target}",
            code="INVALID_STATE_TRANSITION",
            status_code=409,
            details={"current_status": current, "target_status": target},
        )
