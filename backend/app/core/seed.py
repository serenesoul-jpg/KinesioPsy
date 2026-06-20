"""
开发环境演示数据种子。

确保 upload_video 接口可使用 user_id=1 进行联调。
"""

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.enums import InstitutionType, UserRole
from app.models.institution import Institution
from app.models.user import User

# 演示用 bcrypt 哈希（密码: demo123456）
_DEMO_PASSWORD_HASH = "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.G2oX./QdGqK8.G"


async def seed_demo_data() -> None:
    """插入演示机构与用户（若不存在）。"""
    async with AsyncSessionLocal() as session:
        inst_result = await session.execute(
            select(Institution).where(Institution.code == "DEMO-SCHOOL")
        )
        institution = inst_result.scalar_one_or_none()
        if institution is None:
            institution = Institution(
                name="演示中学",
                code="DEMO-SCHOOL",
                institution_type=InstitutionType.SCHOOL,
            )
            session.add(institution)
            await session.flush()

        user_result = await session.execute(select(User).where(User.id == 1))
        user = user_result.scalar_one_or_none()
        if user is None:
            user = User(
                id=1,
                email="student.demo@somamind.local",
                hashed_password=_DEMO_PASSWORD_HASH,
                display_name="演示学生",
                role=UserRole.STUDENT,
                institution_id=institution.id,
                is_active=True,
                is_verified=True,
            )
            session.add(user)

        await session.commit()
