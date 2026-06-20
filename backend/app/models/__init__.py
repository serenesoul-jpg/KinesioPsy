"""统一导出 ORM 模型，供 Alembic 与业务层引用。"""

from app.models.assessment import AssessmentTask, HTPAssessment, ScaleAssessment
from app.models.health_profile import HealthProfile
from app.models.institution import Institution
from app.models.user import User

__all__ = [
    "User",
    "Institution",
    "AssessmentTask",
    "HTPAssessment",
    "ScaleAssessment",
    "HealthProfile",
]
