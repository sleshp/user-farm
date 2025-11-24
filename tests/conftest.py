import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from src.database import Base

pytest_plugins = ("pytest_asyncio",)


@pytest_asyncio.fixture(scope="session")
async def engine():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        future=True,
    )
    return engine


@pytest_asyncio.fixture(scope="session")
async def prepare_db(engine):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield


@pytest_asyncio.fixture
async def session(engine, prepare_db):
    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as s:
        yield s


@pytest_asyncio.fixture(autouse=True)
async def cleanup_db(session):
    await session.execute(text("DELETE FROM users"))
    await session.commit()
