"""
行为指纹特征工程。

将 25 FPS 骨骼点坐标流转化为可解释的运动学特征，
供 PsychologicalMapper 进行心理特质映射。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray

from somamind_ai.types import FeatureSeries, LandmarkStream


@dataclass
class VelocityFeatures:
    """
    运动学速度 / 加速度特征。

    Attributes:
        joint_velocity: 各关节速度序列，shape=(num_frames-1, num_joints)
        joint_acceleration: 各关节加速度序列，shape=(num_frames-2, num_joints)
        mean_speed: 全局平均速度标量
        peak_speed: 峰值速度标量
        joint_names: 参与计算的关节名称
    """

    joint_velocity: NDArray[np.float32]
    joint_acceleration: NDArray[np.float32]
    mean_speed: float
    peak_speed: float
    joint_names: list[str]


@dataclass
class HesitationFeatures:
    """
    犹豫指数相关特征。

    Attributes:
        hesitation_index: 综合犹豫指数 ∈ [0, 1]，越高表示越犹豫
        pause_count: 出手/动作前的明显停顿次数
        pre_action_jitter: 动作前轨迹抖动程度
        mean_pre_action_delay: 平均动作前延迟（秒）
    """

    hesitation_index: float
    pause_count: int
    pre_action_jitter: float
    mean_pre_action_delay: float


@dataclass
class ExposureFeatures:
    """
    空当暴露面积相关特征。

    Attributes:
        exposure_area_series: 逐帧空当暴露面积序列（归一化）
        mean_exposure_area: 平均空当暴露面积
        peak_exposure_area: 峰值空当暴露面积
        vulnerable_window_ratio: 高暴露状态占有效帧比例
    """

    exposure_area_series: FeatureSeries
    mean_exposure_area: float
    peak_exposure_area: float
    vulnerable_window_ratio: float


@dataclass
class MotionFeatures:
    """
    行为指纹特征向量聚合。

    作为 PsychologicalMapper 的输入。
    """

    velocity: VelocityFeatures
    hesitation: HesitationFeatures
    exposure: ExposureFeatures
    raw_vector: NDArray[np.float32] = field(default_factory=lambda: np.array([]))
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转为可序列化字典（用于 MongoDB / 报告摘要）。"""
        return {
            "velocity": {
                "mean_speed": self.velocity.mean_speed,
                "peak_speed": self.velocity.peak_speed,
            },
            "hesitation": {
                "hesitation_index": self.hesitation.hesitation_index,
                "pause_count": self.hesitation.pause_count,
                "pre_action_jitter": self.hesitation.pre_action_jitter,
                "mean_pre_action_delay": self.hesitation.mean_pre_action_delay,
            },
            "exposure": {
                "mean_exposure_area": self.exposure.mean_exposure_area,
                "peak_exposure_area": self.exposure.peak_exposure_area,
                "vulnerable_window_ratio": self.exposure.vulnerable_window_ratio,
            },
            "metadata": self.metadata,
        }


class FeatureExtractor:
    """
    行为指纹特征提取器。

    接收 LandmarkStream，计算对抗场景下的核心运动学特征：
    速度/加速度、犹豫指数、空当暴露面积等。

    Example:
        >>> extractor = FeatureExtractor(fps=25.0)
        >>> features = extractor.extract(landmark_stream)
        >>> features.hesitation.hesitation_index
    """

    # 默认用于速度/犹豫/空当计算的关键关节索引（BlazePose 命名）
    DEFAULT_JOINTS: tuple[str, ...] = (
        "left_wrist",
        "right_wrist",
        "left_shoulder",
        "right_shoulder",
        "left_hip",
        "right_hip",
    )

    def __init__(
        self,
        fps: float = 25.0,
        action_joints: tuple[str, ...] | None = None,
    ) -> None:
        """
        Args:
            fps: 骨骼流采样帧率，须与 LandmarkStream.fps 一致
            action_joints: 重点分析的关节名称列表
        """
        self.fps = fps
        self.action_joints = action_joints or self.DEFAULT_JOINTS

    def extract(self, stream: LandmarkStream) -> MotionFeatures:
        """
        从骨骼点坐标流提取完整行为指纹特征。

        Args:
            stream: 25 FPS 骨骼关键点时序数据

        Returns:
            MotionFeatures: 聚合后的特征对象
        """
        velocity = self.calculate_velocity(stream)
        hesitation = self.calculate_hesitation_index(stream)
        exposure = self.calculate_exposure_area(stream)

        raw_vector = self._assemble_feature_vector(velocity, hesitation, exposure)

        return MotionFeatures(
            velocity=velocity,
            hesitation=hesitation,
            exposure=exposure,
            raw_vector=raw_vector,
            metadata={"fps": stream.fps, "num_frames": stream.num_frames},
        )

    def calculate_velocity(self, stream: LandmarkStream) -> VelocityFeatures:
        """
        计算运动学速度与加速度。

        基于相邻帧关键点位移除以时间间隔得到速度，
        再差分得到加速度。主要用于「出手速度、反应时」等指标。

        Args:
            stream: 骨骼点坐标流，landmarks shape=(num_landmarks, 3)

        Returns:
            VelocityFeatures: 含关节级速度/加速度序列及全局统计量

        TODO:
            - 以髋部为中心做坐标系归一化，消除机位影响
            - 过滤 visibility 低于阈值的帧
            - 输出左右腕峰值速度等对抗专用指标
        """
        coords = stream.to_array()  # (T, L, 3)
        num_frames, num_landmarks, _ = coords.shape
        dt = 1.0 / self.fps

        joint_indices = self._resolve_joint_indices(stream)

        if num_frames < 2:
            empty_vel = np.zeros((0, len(joint_indices)), dtype=np.float32)
            empty_acc = np.zeros((0, len(joint_indices)), dtype=np.float32)
            return VelocityFeatures(
                joint_velocity=empty_vel,
                joint_acceleration=empty_acc,
                mean_speed=0.0,
                peak_speed=0.0,
                joint_names=[stream.landmark_names[i] for i in joint_indices],
            )

        # 取 x,y 平面位移（归一化坐标）
        xy = coords[:, joint_indices, :2]  # (T, J, 2)
        displacement = np.diff(xy, axis=0)  # (T-1, J, 2)
        speed = np.linalg.norm(displacement, axis=2) / dt  # (T-1, J)

        acceleration = np.diff(speed, axis=0) / dt if speed.shape[0] > 1 else np.zeros(
            (0, speed.shape[1]), dtype=np.float32
        )

        return VelocityFeatures(
            joint_velocity=speed.astype(np.float32),
            joint_acceleration=acceleration.astype(np.float32),
            mean_speed=float(np.mean(speed)) if speed.size else 0.0,
            peak_speed=float(np.max(speed)) if speed.size else 0.0,
            joint_names=[stream.landmark_names[i] for i in joint_indices],
        )

    def calculate_hesitation_index(self, stream: LandmarkStream) -> HesitationFeatures:
        """
        计算犹豫指数。

        综合「出手前停顿时长、轨迹抖动、动作启动延迟」等动态特征，
        量化被试在对抗决策中的迟疑程度，映射为焦虑/决策犹豫的代理指标。

        Args:
            stream: 骨骼点坐标流

        Returns:
            HesitationFeatures: 犹豫指数及分解子特征

        TODO:
            - 基于 wrist 速度阈值检测「意图出手但未完成」片段
            - 使用 0.5s 滑动窗口计算轨迹方差作为 jitter
            - 与专家标注对齐后校准 hesitation_index 公式
        """
        velocity = self.calculate_velocity(stream)
        wrist_names = ("left_wrist", "right_wrist")
        wrist_indices = [
            stream.landmark_names.index(n)
            for n in wrist_names
            if n in stream.landmark_names
        ]

        # 占位逻辑：低速帧占比 + 抖动代理
        if velocity.joint_velocity.size == 0:
            return HesitationFeatures(
                hesitation_index=0.0,
                pause_count=0,
                pre_action_jitter=0.0,
                mean_pre_action_delay=0.0,
            )

        coords = stream.to_array()
        low_speed_threshold = 0.05 * self.fps  # 占位阈值，待标定
        wrist_speeds = velocity.joint_velocity[
            :, : len(wrist_indices)
        ] if velocity.joint_velocity.shape[1] >= len(wrist_indices) else velocity.joint_velocity

        pause_mask = wrist_speeds < low_speed_threshold if wrist_speeds.size else np.array([])
        pause_ratio = float(np.mean(pause_mask)) if pause_mask.size else 0.0

        # 轨迹抖动：腕部坐标差分标准差
        if wrist_indices and coords.shape[0] > 1:
            wrist_xy = coords[:, wrist_indices, :2]
            jitter = float(np.std(np.diff(wrist_xy, axis=0)))
        else:
            jitter = 0.0

        # 综合犹豫指数（占位加权，范围裁剪至 [0,1]）
        hesitation_index = float(np.clip(0.6 * pause_ratio + 0.4 * min(jitter * 10, 1.0), 0, 1))

        return HesitationFeatures(
            hesitation_index=hesitation_index,
            pause_count=int(np.sum(pause_mask)) if pause_mask.size else 0,
            pre_action_jitter=jitter,
            mean_pre_action_delay=pause_ratio / self.fps,
        )

    def calculate_exposure_area(self, stream: LandmarkStream) -> ExposureFeatures:
        """
        计算空当暴露面积。

        基于肩、髋、腕等关键点估计躯干投影的 vulnerable 区域面积，
        面积越大表示防御姿态越松散，用于评估自我保护意识。

        Args:
            stream: 骨骼点坐标流

        Returns:
            ExposureFeatures: 逐帧与统计层面的空当暴露特征

        TODO:
            - 使用 Convex Hull 或 bounding box 估算躯干投影面积
            - 结合对手位置（双人场景需多人 Pose）计算相对空当
            - 归一化至人体身高尺度
        """
        coords = stream.to_array()
        num_frames = coords.shape[0]

        if num_frames == 0:
            empty = np.array([], dtype=np.float32)
            return ExposureFeatures(
                exposure_area_series=empty,
                mean_exposure_area=0.0,
                peak_exposure_area=0.0,
                vulnerable_window_ratio=0.0,
            )

        def _safe_index(name: str) -> int | None:
            return stream.landmark_names.index(name) if name in stream.landmark_names else None

        ls = _safe_index("left_shoulder")
        rs = _safe_index("right_shoulder")
        lh = _safe_index("left_hip")
        rh = _safe_index("right_hip")

        exposure_series = np.zeros(num_frames, dtype=np.float32)

        for t in range(num_frames):
            points: list[np.ndarray] = []
            for idx in (ls, rs, lh, rh):
                if idx is not None and coords[t, idx, 2] > 0.3:  # visibility 过滤
                    points.append(coords[t, idx, :2])

            if len(points) >= 3:
                pts = np.array(points)
                # 占位：用轴对齐包围盒面积近似空当暴露
                exposure_series[t] = float(
                    (pts[:, 0].max() - pts[:, 0].min())
                    * (pts[:, 1].max() - pts[:, 1].min())
                )

        high_threshold = float(np.percentile(exposure_series, 75)) if exposure_series.size else 0.0
        vulnerable_ratio = (
            float(np.mean(exposure_series > high_threshold))
            if exposure_series.size and high_threshold > 0
            else 0.0
        )

        return ExposureFeatures(
            exposure_area_series=exposure_series,
            mean_exposure_area=float(np.mean(exposure_series)),
            peak_exposure_area=float(np.max(exposure_series)),
            vulnerable_window_ratio=vulnerable_ratio,
        )

    def _resolve_joint_indices(self, stream: LandmarkStream) -> list[int]:
        """将关节名称解析为在 landmark_names 中的索引。"""
        indices: list[int] = []
        for name in self.action_joints:
            if name in stream.landmark_names:
                indices.append(stream.landmark_names.index(name))
        return indices or list(range(min(6, stream.num_landmarks)))

    @staticmethod
    def _assemble_feature_vector(
        velocity: VelocityFeatures,
        hesitation: HesitationFeatures,
        exposure: ExposureFeatures,
    ) -> NDArray[np.float32]:
        """将各子特征拼接为一维向量，供 ML 模型输入。"""
        parts = [
            velocity.mean_speed,
            velocity.peak_speed,
            hesitation.hesitation_index,
            hesitation.pre_action_jitter,
            hesitation.mean_pre_action_delay,
            exposure.mean_exposure_area,
            exposure.peak_exposure_area,
            exposure.vulnerable_window_ratio,
        ]
        return np.array(parts, dtype=np.float32)
