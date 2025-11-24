import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user_model import User


class UserRepository:
    @staticmethod
    async def create_user(session: AsyncSession, user: User) -> User:
        session.add(user)
        await session.flush()
        await session.refresh(user)
        return user

    @staticmethod
    async def get_user(session: AsyncSession, user_id: uuid.UUID) -> User | None:
        result = await session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_all_users(session: AsyncSession) -> list[User]:
        result = await session.execute(select(User))
        return result.scalars().all()

    @staticmethod
    async def lock_user(session: AsyncSession, user_id: uuid.UUID) -> User:
        result = await session.execute(
            update(User)
            .where(
                User.id == user_id,
                (User.locktime.is_(None))
                | (User.locktime < datetime.now(timezone.utc)),
            )
            .values(locktime=datetime.now(timezone.utc) + timedelta(minutes=15))
            .returning(User)
        )
        user = result.scalar_one_or_none()
        return user

    @staticmethod
    async def unlock_user(session: AsyncSession, user_id: uuid.UUID) -> User:
        result = await session.execute(
            update(User).where(User.id == user_id).values(locktime=None).returning(User)
        )
        user = result.scalar_one_or_none()
        return user

    @staticmethod
    async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
        stmt = select(User).where(User.login == email)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
