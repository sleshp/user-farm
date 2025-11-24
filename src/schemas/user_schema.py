import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from src.models.user_model import DomainType, EnvType


class UserCreateSchema(BaseModel):
    login: str
    password: str = Field(min_length=8, max_length=72)
    project_id: uuid.UUID
    env: EnvType
    domain: DomainType


class UserReadSchema(BaseModel):
    id: uuid.UUID
    created_at: datetime
    login: str
    project_id: uuid.UUID
    env: EnvType
    domain: DomainType
    locktime: datetime | None

    class Config:
        from_attributes = True


class UserLoginSchema(BaseModel):
    login: str
    password: str


class TokenSchema(BaseModel):
    access_token: str
    token_type: str
