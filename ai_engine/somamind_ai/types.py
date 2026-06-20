"""
行为指纹模块公共类型定义。

统一骨骼点坐标流、特征向量与心理得分的数据结构，
供姿态估计、特征工程与映射模型之间传递。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray

# 单帧 landmarks 数组形状: (num_landmarks, D)，D=3 表示 (x, y, visibility)
LandmarkArray = NDArray[np.float32]
# 速度 / 加速度序列形状: (num_frames, num_joints) 或 (num_frames,)
FeatureSeries = NDArray[np.float32]


@dataclass(frozen=True)
class LandmarkFrame:
    """
    单帧骨骼关键点快照。

    Attributes:
        frame_index: 帧序号（从 0 开始，对应 25 FPS 采样后序列）
        timestamp: 时间戳（秒）
        landmarks: 关键点坐标，shape=(num_landmarks, 3)，
                   列依次为归一化 x, y 与 visibility/confidence
    """

    frame_index: int
    timestamp: float
    landmarks: LandmarkArray


@dataclass
class LandmarkStream:
    """
    骨骼关键点坐标流（时序数据）。

    按《实现路径》要求以 25 FPS 采样，BlazePose 默认输出 33 个关键点，
    满足「≥25 点/帧」的业务指标。

    Attributes:
        fps: 采样帧率，固定为 25.0
        frames: 按时间排序的帧列表
        num_landmarks: 每帧关键点数量
        landmark_names: 关键点名称列表（与 landmarks 行索引对齐）
        video_path: 源视频路径（推理完成后调用方应销毁原视频）
        duration_sec: 视频有效时长（秒）
        metadata: 附加元信息（分辨率、模型版本等）
    """

    fps: float
    frames: list[LandmarkFrame]
    num_landmarks: int
    landmark_names: list[str]
    video_path: str
    duration_sec: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_array(self) -> NDArray[np.float32]:
        """
        将坐标流堆叠为三维数组。

        Returns:
            shape=(num_frames, num_landmarks, 3) 的 float32 数组
        """
        if not self.frames:
            return np.empty((0, self.num_landmarks, 3), dtype=np.float32)
        return np.stack([f.landmarks for f in self.frames], axis=0)

    @property
    def num_frames(self) -> int:
        """帧总数。"""
        return len(self.frames)
