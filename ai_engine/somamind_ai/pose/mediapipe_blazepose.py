"""
MediaPipe BlazePose 姿态估计实现。

使用 Google MediaPipe Pose 解决方案，在普通 RGB 视频上
实时/离线提取 33 个全身关键点，并重采样至 25 FPS。
"""

from __future__ import annotations

from typing import Any

import numpy as np

from somamind_ai.pose.base import BasePoseEstimator
from somamind_ai.types import LandmarkFrame, LandmarkStream

# BlazePose 33 关键点名称（与 MediaPipe PoseLandmark 枚举顺序一致）
_BLAZEPOSE_LANDMARK_NAMES: list[str] = [
    "nose",
    "left_eye_inner", "left_eye", "left_eye_outer",
    "right_eye_inner", "right_eye", "right_eye_outer",
    "left_ear", "right_ear",
    "mouth_left", "mouth_right",
    "left_shoulder", "right_shoulder",
    "left_elbow", "right_elbow",
    "left_wrist", "right_wrist",
    "left_pinky", "right_pinky",
    "left_index", "right_index",
    "left_thumb", "right_thumb",
    "left_hip", "right_hip",
    "left_knee", "right_knee",
    "left_ankle", "right_ankle",
    "left_heel", "right_heel",
    "left_foot_index", "right_foot_index",
]


class MediaPipeBlazePoseEstimator(BasePoseEstimator):
    """
    基于 MediaPipe BlazePose 的姿态估计器。

    处理流程（骨架）：
        1. OpenCV 读取视频并按 TARGET_FPS 重采样
        2. 逐帧调用 MediaPipe Pose 推理
        3. One Euro Filter 平滑（TODO）
        4. 封装为 LandmarkStream 返回

    Example:
        >>> estimator = MediaPipeBlazePoseEstimator()
        >>> stream = estimator.extract_landmarks("session.mp4")
        >>> print(stream.num_frames, stream.num_landmarks)
    """

    def __init__(
        self,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
        enable_smoothing: bool = True,
    ) -> None:
        """
        Args:
            model_complexity: BlazePose 模型复杂度 0/1/2（越高越精确，越慢）
            min_detection_confidence: 人体检测最低置信度
            min_tracking_confidence: 跟踪最低置信度
            enable_smoothing: 是否启用 One Euro Filter 平滑（占位）
        """
        self._model_complexity = model_complexity
        self._min_detection_confidence = min_detection_confidence
        self._min_tracking_confidence = min_tracking_confidence
        self._enable_smoothing = enable_smoothing
        # 延迟加载，避免未安装 mediapipe 时阻塞其他模块导入
        self._mp_pose: Any = None

    def _get_mp_pose_module(self) -> Any:
        """延迟导入 MediaPipe Pose 模块。"""
        if self._mp_pose is None:
            import mediapipe as mp

            self._mp_pose = mp.solutions.pose
        return self._mp_pose

    @property
    def num_landmarks(self) -> int:
        return len(_BLAZEPOSE_LANDMARK_NAMES)

    @property
    def landmark_names(self) -> list[str]:
        return list(_BLAZEPOSE_LANDMARK_NAMES)

    def extract_landmarks(self, video_path: str) -> LandmarkStream:
        """
        从视频提取 25 FPS 骨骼关键点坐标流。

        坐标系：MediaPipe 归一化坐标，x/y ∈ [0, 1]（相对帧宽高），
        第三列为 visibility（可见度置信度）。
        """
        self.validate_video_path(video_path)

        import cv2

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频: {video_path}")

        source_fps = cap.get(cv2.CAP_PROP_FPS) or self.TARGET_FPS
        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_source_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration_sec = total_source_frames / source_fps if source_fps > 0 else 0.0

        # 计算需采样的源帧索引，均匀重采样至 25 FPS
        sample_indices = self._build_sample_indices(
            source_fps=source_fps,
            total_frames=total_source_frames,
            target_fps=self.TARGET_FPS,
        )

        frames: list[LandmarkFrame] = []
        metadata: dict[str, Any] = {
            "model": "mediapipe_blazepose",
            "model_complexity": self._model_complexity,
            "source_fps": source_fps,
            "frame_width": frame_width,
            "frame_height": frame_height,
            "smoothing_enabled": self._enable_smoothing,
        }

        with self._get_mp_pose_module().Pose(
            static_image_mode=False,
            model_complexity=self._model_complexity,
            min_detection_confidence=self._min_detection_confidence,
            min_tracking_confidence=self._min_tracking_confidence,
        ) as pose:
            for out_index, src_index in enumerate(sample_indices):
                cap.set(cv2.CAP_PROP_POS_FRAMES, src_index)
                success, bgr_frame = cap.read()
                if not success:
                    continue

                rgb_frame = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
                results = pose.process(rgb_frame)
                landmarks = self._results_to_array(results)

                # TODO: 接入 One Euro Filter / 卡尔曼滤波平滑
                if self._enable_smoothing:
                    landmarks = self._smooth_landmarks_placeholder(landmarks)

                timestamp = out_index / self.TARGET_FPS
                frames.append(
                    LandmarkFrame(
                        frame_index=out_index,
                        timestamp=timestamp,
                        landmarks=landmarks,
                    )
                )

        cap.release()

        if not frames:
            raise ValueError(f"视频未提取到有效骨骼帧: {video_path}")

        return LandmarkStream(
            fps=self.TARGET_FPS,
            frames=frames,
            num_landmarks=self.num_landmarks,
            landmark_names=self.landmark_names,
            video_path=video_path,
            duration_sec=duration_sec,
            metadata=metadata,
        )

    @staticmethod
    def _build_sample_indices(
        source_fps: float,
        total_frames: int,
        target_fps: float,
    ) -> list[int]:
        """按目标帧率生成源视频帧索引列表。"""
        if total_frames <= 0:
            return []

        duration = total_frames / max(source_fps, 1e-6)
        num_output = max(1, int(duration * target_fps))
        indices: list[int] = []

        for i in range(num_output):
            t = i / target_fps
            src_index = int(round(t * source_fps))
            src_index = min(src_index, total_frames - 1)
            indices.append(src_index)

        return indices

    def _results_to_array(self, results: Any) -> np.ndarray:
        """
        将 MediaPipe Pose 结果转为 (num_landmarks, 3) 数组。

        若当前帧未检测到人体，返回全零数组（后续可由质量评分过滤）。
        """
        arr = np.zeros((self.num_landmarks, 3), dtype=np.float32)

        if results.pose_landmarks is None:
            return arr

        for i, lm in enumerate(results.pose_landmarks.landmark):
            if i >= self.num_landmarks:
                break
            arr[i, 0] = lm.x
            arr[i, 1] = lm.y
            arr[i, 2] = lm.visibility

        return arr

    @staticmethod
    def _smooth_landmarks_placeholder(landmarks: np.ndarray) -> np.ndarray:
        """
        骨骼点平滑占位。

        TODO: 实现 One Euro Filter 或卡尔曼滤波，输入/输出 shape 不变。
        """
        return landmarks
