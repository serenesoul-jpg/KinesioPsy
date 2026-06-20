"""
心理健康档案领域服务（骨架）。

负责档案创建与多模态评测结果聚合，
HTP / 量表 / 动捕特征融合逻辑将在后续阶段实现。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.health_profile import HealthProfile
from app.schemas.health_profile import HealthProfileCreate


class HealthProfileService:
    """心理健康档案应用服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_profile(self, payload: HealthProfileCreate) -> HealthProfile:
        """
        创建心理健康档案。

        TODO:
        - 校验外键关联的 HTP / 量表 / 任务记录存在且归属同一用户
        - 调用融合引擎生成 summary_scores
        - 评估 risk_level 并触发预警
        """
        profile = HealthProfile(
            user_id=payload.user_id,
            institution_id=payload.institution_id,
            htp_assessment_id=payload.htp_assessment_id,
            scale_assessment_id=payload.scale_assessment_id,
            latest_assessment_task_id=payload.latest_assessment_task_id,
            summary_scores=payload.summary_scores,
            risk_level=payload.risk_level,
            report_summary=payload.report_summary,
            motion_features_summary=payload.motion_features_summary,
        )
        self.db.add(profile)
        await self.db.flush()
        await self.db.refresh(profile)
        return profile
