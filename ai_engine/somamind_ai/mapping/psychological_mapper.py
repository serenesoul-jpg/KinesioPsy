"""
心理状态映射模型。

将行为指纹特征向量映射为「焦虑水平、冲动控制、抗挫折能力」等
多维心理指标得分。生产环境使用 XGBoost 有监督模型；
当前为规则 + 模型接口骨架。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from somamind_ai.features.feature_extractor import MotionFeatures

# 心理维度常量（与 backend HealthProfile.summary_scores 键名对齐）
DIMENSION_ANXIETY = "anxiety_level"
DIMENSION_IMPULSE_CONTROL = "impulse_control"
DIMENSION_FRUSTRATION_TOLERANCE = "frustration_tolerance"


@dataclass
class PsychologicalScores:
    """
    多维心理特质得分。

    各维度得分建议归一化至 [0, 100]，分数越高表示该维度特征越显著
    （具体方向性需与心理学专家标定，如焦虑「越高越焦虑」）。

    Attributes:
        anxiety_level: 焦虑水平
        impulse_control: 冲动控制（可反向编码，越高表示控制力越强）
        frustration_tolerance: 抗挫折能力
        confidence: 各维度置信度 ∈ [0, 1]
        needs_manual_review: 是否建议人工复核
        model_version: 映射模型版本号
        raw_details: 模型输出的附加解释信息
    """

    anxiety_level: float
    impulse_control: float
    frustration_tolerance: float
    confidence: dict[str, float] = field(default_factory=dict)
    needs_manual_review: bool = False
    model_version: str = "0.1.0-placeholder"
    raw_details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转为 backend summary_scores 兼容格式。"""
        return {
            DIMENSION_ANXIETY: self.anxiety_level,
            DIMENSION_IMPULSE_CONTROL: self.impulse_control,
            DIMENSION_FRUSTRATION_TOLERANCE: self.frustration_tolerance,
            "confidence": self.confidence,
            "needs_manual_review": self.needs_manual_review,
            "model_version": self.model_version,
        }


class PsychologicalMapper:
    """
    行为指纹 → 心理特质映射器。

    支持两种推理模式（骨架）：
        1. rule_based: 基于专家规则的启发式映射（默认，无需模型文件）
        2. xgboost: 加载预训练 XGBoost 模型进行回归/分类

    Example:
        >>> mapper = PsychologicalMapper()
        >>> scores = mapper.predict(motion_features)
        >>> scores.anxiety_level
    """

    def __init__(
        self,
        model_path: str | Path | None = None,
        mode: str = "rule_based",
        review_confidence_threshold: float = 0.5,
    ) -> None:
        """
        Args:
            model_path: XGBoost 模型文件路径（.json / .ubj），mode=xgboost 时必填
            mode: 推理模式，"rule_based" 或 "xgboost"
            review_confidence_threshold: 置信度低于此值时标记需人工复核
        """
        self.model_path = Path(model_path) if model_path else None
        self.mode = mode
        self.review_confidence_threshold = review_confidence_threshold
        self._model: Any = None  # xgboost.Booster 占位

        if self.mode == "xgboost":
            self._load_xgboost_model()

    def predict(self, features: MotionFeatures) -> PsychologicalScores:
        """
        将行为指纹特征映射为心理维度得分。

        Args:
            features: FeatureExtractor 输出的 MotionFeatures

        Returns:
            PsychologicalScores: 多维心理得分及置信度

        Note:
            AI 得分仅供筛查与辅助，禁止作为唯一诊断依据。
        """
        vector = features.raw_vector
        if vector.size == 0:
            vector = self._build_vector_from_structured(features)

        if self.mode == "xgboost" and self._model is not None:
            return self._predict_xgboost(vector, features)
        return self._predict_rule_based(vector, features)

    def predict_batch(
        self, features_list: list[MotionFeatures]
    ) -> list[PsychologicalScores]:
        """批量推理接口占位。"""
        return [self.predict(f) for f in features_list]

    def _load_xgboost_model(self) -> None:
        """
        加载 XGBoost 预训练模型。

        TODO:
            - 从 model_path 加载 Booster
            - 校验 feature_names 与 raw_vector 维度一致
            - 支持模型版本热更新
        """
        if self.model_path is None or not self.model_path.is_file():
            # 骨架阶段：模型文件缺失时回退规则模式
            self._model = None
            return

        try:
            import xgboost as xgb

            booster = xgb.Booster()
            booster.load_model(str(self.model_path))
            self._model = booster
        except Exception:
            self._model = None

    def _predict_xgboost(
        self,
        vector: NDArray[np.float32],
        features: MotionFeatures,
    ) -> PsychologicalScores:
        """
        XGBoost 模型推理占位。

        TODO:
            - 多输出头或三个独立 Booster 分别预测各维度
            - 输出 SHAP 值写入 raw_details 以支持可解释性
        """
        import xgboost as xgb

        dmatrix = xgb.DMatrix(vector.reshape(1, -1))
        # 占位：假设模型输出 shape=(1, 3)
        pred = self._model.predict(dmatrix) if self._model else np.zeros((1, 3))

        scores = PsychologicalScores(
            anxiety_level=float(pred[0][0]) if pred.size >= 1 else 50.0,
            impulse_control=float(pred[0][1]) if pred.size >= 2 else 50.0,
            frustration_tolerance=float(pred[0][2]) if pred.size >= 3 else 50.0,
            confidence={
                DIMENSION_ANXIETY: 0.7,
                DIMENSION_IMPULSE_CONTROL: 0.7,
                DIMENSION_FRUSTRATION_TOLERANCE: 0.7,
            },
            model_version="xgboost-placeholder",
            raw_details={"mode": "xgboost", "feature_dim": int(vector.size)},
        )
        scores.needs_manual_review = any(
            c < self.review_confidence_threshold for c in scores.confidence.values()
        )
        return scores

    def _predict_rule_based(
        self,
        vector: NDArray[np.float32],
        features: MotionFeatures,
    ) -> PsychologicalScores:
        """
        基于专家启发式规则的映射占位。

        映射逻辑（待专家标定）：
            - 犹豫指数 ↑ → 焦虑水平 ↑
            - 峰值速度 ↑ 且犹豫 ↓ → 冲动控制 ↓
            - 失误恢复时间 ↓、空当暴露 ↓ → 抗挫折能力 ↑
        """
        h = features.hesitation.hesitation_index
        peak = features.velocity.peak_speed
        exposure = features.exposure.mean_exposure_area

        anxiety = float(np.clip(h * 100, 0, 100))
        impulse = float(np.clip(100 - h * 50 + peak * 10, 0, 100))
        frustration = float(np.clip(100 - exposure * 200, 0, 100))

        confidence = {
            DIMENSION_ANXIETY: float(np.clip(0.9 - h * 0.3, 0.3, 0.95)),
            DIMENSION_IMPULSE_CONTROL: 0.65,
            DIMENSION_FRUSTRATION_TOLERANCE: 0.65,
        }

        scores = PsychologicalScores(
            anxiety_level=anxiety,
            impulse_control=impulse,
            frustration_tolerance=frustration,
            confidence=confidence,
            model_version="rule-based-v0.1",
            raw_details={
                "mode": "rule_based",
                "inputs": {
                    "hesitation_index": h,
                    "peak_speed": peak,
                    "mean_exposure_area": exposure,
                },
            },
        )
        scores.needs_manual_review = any(
            c < self.review_confidence_threshold for c in confidence.values()
        )
        return scores

    @staticmethod
    def _build_vector_from_structured(features: MotionFeatures) -> NDArray[np.float32]:
        """当 raw_vector 为空时，从结构化特征重建输入向量。"""
        return np.array(
            [
                features.velocity.mean_speed,
                features.velocity.peak_speed,
                features.hesitation.hesitation_index,
                features.exposure.mean_exposure_area,
            ],
            dtype=np.float32,
        )
