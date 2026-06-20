"""
领域枚举定义。

集中管理评测任务状态、用户角色等有限状态集合，
供 Models 与 Schemas 共用，保证状态机一致性。
"""

import enum


class AssessmentTaskStatus(str, enum.Enum):
    """评测任务状态机：pending → processing → completed / failed"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class UserRole(str, enum.Enum):
    """RBAC 角色枚举，对应《实现路径》权限矩阵。"""

    STUDENT = "student"           # 学生
    PARENT = "parent"             # 家长
    COACH = "coach"               # 教练
    COUNSELOR = "counselor"       # 心理咨询师
    TEACHER = "teacher"           # 班主任
    ADMIN = "admin"               # 机构管理员
    SUPER_ADMIN = "super_admin"   # 系统超级管理员


class InstitutionType(str, enum.Enum):
    """机构类型：学校 / 社区 / 培训机构等。"""

    SCHOOL = "school"
    COMMUNITY = "community"
    TRAINING = "training"
    OTHER = "other"


class AssessmentTaskType(str, enum.Enum):
    """评测任务类型，决定异步推理流水线分支。"""

    MOTION_CAPTURE = "motion_capture"   # 动捕视频评测
    HTP = "htp"                         # 房树人绘画
    SCALE = "scale"                     # 心理量表
    MULTIMODAL = "multimodal"           # 多模态融合评测


class RiskLevel(str, enum.Enum):
    """心理健康档案风险等级，用于预警触发。"""

    NORMAL = "normal"
    ATTENTION = "attention"     # 需关注
    WARNING = "warning"         # 预警
    CRITICAL = "critical"       # 严重，需人工复核
