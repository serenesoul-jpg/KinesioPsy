"""
体心共育（SomaMind）FastAPI 应用入口。

职责：
- 初始化 FastAPI 实例与生命周期（数据库连接等）
- 注册 API 路由
- 挂载全局异常处理器
- 配置 CORS 与健康检查
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import engine
from app.core.exceptions import AppException
from app.core.init_db import init_db
from app.schemas.common import ErrorResponse

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    应用生命周期管理。

    启动：预热数据库连接池、开发环境自动建表
    关闭：释放连接池资源
    """
    if settings.debug:
        await init_db()
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    """应用工厂：便于测试时创建独立实例。"""

    app = FastAPI(
        title=settings.app_name,
        description="体心共育青少年心理健康服务系统 — 云端 API",
        version="0.1.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )

    # ── CORS（生产环境应收紧 allow_origins）────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── 路由注册 ───────────────────────────────────────────
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    # ── 全局异常处理 ───────────────────────────────────────
    register_exception_handlers(app)

    # ── 健康检查 ───────────────────────────────────────────
    @app.get("/health", tags=["系统"], summary="健康检查")
    async def health_check() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name}

    return app


def register_exception_handlers(app: FastAPI) -> None:
    """注册统一异常处理器，避免敏感堆栈信息泄露至客户端。"""

    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request, exc: AppException
    ) -> JSONResponse:
        """业务异常 → 标准 JSON 错误体。"""
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                code=exc.code,
                message=exc.message,
                details=exc.details or None,
            ).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Pydantic / FastAPI 请求校验失败。"""
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=ErrorResponse(
                code="REQUEST_VALIDATION_ERROR",
                message="请求参数校验失败",
                details={"errors": exc.errors()},
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        """
        未捕获异常兜底。

        生产环境禁止返回 exc 详情；仅记录至审计日志（TODO）。
        """
        message = str(exc) if settings.debug else "服务器内部错误，请稍后重试"
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                code="INTERNAL_SERVER_ERROR",
                message=message,
            ).model_dump(),
        )


# Uvicorn 默认入口：uvicorn app.main:app --reload
app = create_app()
