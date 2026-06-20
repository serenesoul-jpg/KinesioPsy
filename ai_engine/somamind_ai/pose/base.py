"""
姿态估计抽象基类。

定义所有 Pose Estimator 实现必须遵循的接口，
便于在 MediaPipe / YOLOv8-Pose 等后端之间切换。
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from somamind_ai.types import LandmarkStream


class BasePoseEstimator(ABC):
    """
    人体姿态估计器抽象基类。

    子类须实现 extract_landmarks()，从 RGB 视频中提取
    固定帧率（默认 25 FPS）的骨骼关键点坐标流。
    """

    #: 目标采样帧率，与《实现路径》3.1 节对齐
    TARGET_FPS: float = 25.0

    @property
    @abstractmethod
    def num_landmarks(self) -> int:
        """每帧输出的关键点数量。"""

    @property
    @abstractmethod
    def landmark_names(self) -> list[str]:
        """关键点名称列表，索引与 landmarks 数组行号一致。"""

    @abstractmethod
    def extract_landmarks(self, video_path: str) -> LandmarkStream:
        """
        从视频文件提取骨骼关键点坐标流。

        Args:
            video_path: 本地视频文件路径（支持 mp4/avi 等 OpenCV 可读格式）

        Returns:
            LandmarkStream: 25 FPS 采样的时序骨骼点数据

        Raises:
            FileNotFoundError: 视频文件不存在
            ValueError: 视频无法解码或有效帧数为 0

        Note:
            调用方在持久化骨骼坐标后，应按合规策略销毁原始视频。
        """
        ...

    def validate_video_path(self, video_path: str) -> None:
        """校验视频路径有效性（供子类复用）。"""
        from pathlib import Path

        path = Path(video_path)
        if not path.is_file():
            raise FileNotFoundError(f"视频文件不存在: {video_path}")
