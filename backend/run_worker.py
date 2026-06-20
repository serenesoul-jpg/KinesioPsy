#!/usr/bin/env python
"""
Celery Worker 启动脚本。

用法（在 backend 目录下）：
    python run_worker.py

等效命令：
    celery -A app.core.celery_app:celery_app worker --loglevel=info -Q somamind_assessment
"""

from app.core.celery_app import celery_app
from app.core.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    celery_app.worker_main(
        argv=[
            "worker",
            "--loglevel=info",
            f"-Q{settings.celery_task_default_queue}",
            "--concurrency=2",
        ]
    )
