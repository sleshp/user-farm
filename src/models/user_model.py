import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import TIMESTAMP, Enum, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class EnvType(enum.Enum):
    prod = "prod"
    preprod = "preprod"
    stage = "stage"


class DomainType(enum.Enum):
    canary = "canary"
    regular = "regular"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    login: Mapped[str] = mapped_column(String(255), nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    env: Mapped[EnvType] = mapped_column(
        Enum(EnvType, native_enum=False), nullable=False
    )
    domain: Mapped[DomainType] = mapped_column(
        Enum(DomainType, native_enum=False), nullable=False
    )
    locktime: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=True,
        default=None,
    )

    def is_locked(self) -> bool:
        now = datetime.now(timezone.utc)
        return not (self.locktime is None) and now < self.locktime
