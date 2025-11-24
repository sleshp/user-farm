import os
import uuid
from datetime import datetime, timezone, timedelta

from fastapi import HTTPException
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from jose import jwt, JWTError
from src.exceptions import UserAlreadyLockedError, UserNotFoundError
from src.models.user_model import User
from src.repositories.user_repository import UserRepository
from src.schemas.user_schema import UserCreateSchema

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_auth_data() -> dict:
    return {
        "secret_key": os.getenv("JWT_SECRET_KEY", "12345"),
        "algorithm": os.getenv("JWT_ALGORITHM", "HS256"),
    }


class UserService:
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    async def get_all_users(session: AsyncSession) -> list[User]:
        return await UserRepository.get_all_users(session)

    @staticmethod
    async def create_user(session: AsyncSession, user: UserCreateSchema) -> User:
        data = user.model_dump()
        data["password"] = UserService.hash_password(data["password"])
        new_user = User(**data)
        created_user = await UserRepository.create_user(session, new_user)
        await session.commit()
        return created_user

    @staticmethod
    async def lock_user(session: AsyncSession, user_id: uuid.UUID) -> User:
        user = await UserRepository.get_user(session, user_id)
        if user is None:
            raise UserNotFoundError()

        locked_user = await UserRepository.lock_user(session, user_id)
        if locked_user is None:
            raise UserAlreadyLockedError()
        await session.commit()
        return locked_user

    @staticmethod
    async def unlock_user(session: AsyncSession, user_id: uuid.UUID) -> User:
        user = await UserRepository.unlock_user(session, user_id)
        if user is None:
            raise UserNotFoundError()
        await session.commit()
        return user

    @staticmethod
    def create_access_token(data: dict) -> str:
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(minutes=30)
        to_encode.update({"exp": expire})
        auth_data = get_auth_data()
        encode_jwt = jwt.encode(to_encode, auth_data['secret_key'], algorithm=auth_data['algorithm'])
        return encode_jwt

    @staticmethod
    async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
        return await UserRepository.get_user_by_email(session, email)

    @staticmethod
    async def get_current_user_by_token(session: AsyncSession, token: str):
        try:
            auth_data = get_auth_data()
            payload = jwt.decode(token, auth_data['secret_key'], algorithms=[auth_data['algorithm']])
            user_id: str = payload.get("sub")
            if user_id is None:
                raise HTTPException(status_code=401, detail="Invalid token")
        except JWTError:
            raise HTTPException(status_code=401, detail="Invalid token")

        user = await UserRepository.get_user(session, uuid.UUID(user_id))
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user
