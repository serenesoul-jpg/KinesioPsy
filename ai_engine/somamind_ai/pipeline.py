"""
行为指纹推理流水线（编排入口）。

串联：姿态估计 → 特征工程 → 心理映射，
供 FastAPI 推理服务或消息队列 Worker 调用。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from somamind_ai.features.feature_extractor import FeatureExtractor, MotionFeatures
from somamind_ai.mapping.psychological_mapper import PsychologicalMapper, PsychologicalScores
from somamind_ai.pose.base import BasePoseEstimator
from somamind_ai.pose.mediapipe_blazepose import MediaPipeBlazePoseEstimator
from somamind_ai.types import LandmarkStream


@dataclass
class InferenceResult:
    """单次视频推理完整结果（脱敏数据，不含原始视频）。"""

    landmark_stream: LandmarkStream
    motion_features: MotionFeatures
    psychological_scores: PsychologicalScores
    metadata: dict[str, Any]


class BehaviorFingerprintPipeline:
    """
    行为指纹端到端推理流水线。

    Example:
        >>> pipeline = BehaviorFingerprintPipeline()
        >>> result = pipeline.run("session.mp4")
        >>> result.psychological_scores.to_dict()
    """

    def __init__(
        self,
        pose_estimator: BasePoseEstimator | None = None,
        feature_extractor: FeatureExtractor | None = None,
        psychological_mapper: PsychologicalMapper | None = None,
    ) -> None:
        self.pose_estimator = pose_estimator or MediaPipeBlazePoseEstimator()
        self.feature_extractor = feature_extractor or FeatureExtractor(
            fps=self.pose_estimator.TARGET_FPS
        )
        self.psychological_mapper = psychological_mapper or PsychologicalMapper()

    def run(self, video_path: str) -> InferenceResult:
        """
        执行完整推理流程。

        Args:
            video_path: 本地视频路径

        Returns:
            InferenceResult: 骨骼流、运动特征、心理得分

        Note:
            调用方须在获得结果后按合规策略销毁 video_path 对应原始文件。
        """
        stream = self.pose_estimator.extract_landmarks(video_path)
        motion = self.feature_extractor.extract(stream)
        scores = self.psychological_mapper.predict(motion)

        return InferenceResult(
            landmark_stream=stream,
            motion_features=motion,
            psychological_scores=scores,
            metadata={
                "video_path": video_path,
                "num_frames": stream.num_frames,
                "model_version": scores.model_version,
            },
        )
