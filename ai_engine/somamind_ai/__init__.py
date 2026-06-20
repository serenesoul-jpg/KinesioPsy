"""
体心共育（SomaMind）AI 推理引擎 — 行为指纹模块。

独立部署的动捕推理服务，负责：
  视频 → 骨骼关键点流 → 运动学特征 → 心理维度得分

合规说明：本模块仅输出脱敏后的骨骼坐标与衍生特征；
原始视频应在调用方或本服务推理完成后按策略销毁，禁止持久化明文视频。
"""

__version__ = "0.1.0"

from somamind_ai.features.feature_extractor import FeatureExtractor, MotionFeatures
from somamind_ai.mapping.psychological_mapper import PsychologicalMapper, PsychologicalScores
from somamind_ai.pose.base import BasePoseEstimator
from somamind_ai.pose.mediapipe_blazepose import MediaPipeBlazePoseEstimator
from somamind_ai.types import LandmarkFrame, LandmarkStream

__all__ = [
    "BasePoseEstimator",
    "MediaPipeBlazePoseEstimator",
    "FeatureExtractor",
    "MotionFeatures",
    "PsychologicalMapper",
    "PsychologicalScores",
    "LandmarkFrame",
    "LandmarkStream",
]
