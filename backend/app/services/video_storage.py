"""
视频临时存储服务（模拟 OSS）。

上传视频写入本地临时目录，数据库仅存加密路径引用；
推理完成后按合规策略删除原始文件。
"""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import get_settings
from app.core.security import encrypt_sensitive, hash_video_reference

settings = get_settings()

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}


class VideoStorageService:
    """视频文件临时存储（OSS 占位实现）。"""

    def __init__(self, upload_dir: str | None = None) -> None:
        self.upload_dir = Path(upload_dir or settings.temp_upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def save_upload(self, file: UploadFile) -> tuple[str, Path]:
        """
        保存上传视频到临时目录。

        Returns:
            (oss_key, absolute_path)
            oss_key 为相对存储键，入库前需加密
        """
        suffix = Path(file.filename or "video.mp4").suffix.lower()
        if suffix not in ALLOWED_VIDEO_EXTENSIONS:
            suffix = ".mp4"

        object_name = f"{uuid.uuid4().hex}{suffix}"
        absolute_path = self.upload_dir / object_name
        oss_key = f"temp/{object_name}"

        # 分块写入，避免大文件占满内存
        max_bytes = settings.max_upload_size_mb * 1024 * 1024
        written = 0

        with absolute_path.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                written += len(chunk)
                if written > max_bytes:
                    absolute_path.unlink(missing_ok=True)
                    raise ValueError(
                        f"视频大小超过限制（{settings.max_upload_size_mb} MB）"
                    )
                out.write(chunk)

        return oss_key, absolute_path

    @staticmethod
    def encrypt_storage_reference(oss_key: str) -> str:
        """加密 OSS 存储键后写入数据库。"""
        return encrypt_sensitive(hash_video_reference(oss_key))

    def delete_file(self, absolute_path: Path) -> None:
        """
        删除临时视频文件（合规：骨骼点提取后销毁原视频）。
        """
        if absolute_path.is_file():
            absolute_path.unlink(missing_ok=True)

    def resolve_absolute_path(self, oss_key: str) -> Path:
        """由 oss_key 还原本地绝对路径（Worker 内部使用）。"""
        filename = Path(oss_key).name
        return self.upload_dir / filename
