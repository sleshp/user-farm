import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.models.user_model import DomainType, EnvType, User
from src.repositories.user_repository import UserRepository


def make_user() -> User:
    return User(
        login="test-login",
        password="pass",
        project_id=uuid.uuid4(),
        env=EnvType.prod,
        domain=DomainType.regular,
    )


@pytest.mark.asyncio
async def test_create_user(session):
    user = make_user()

    created = await UserRepository.create_user(session, user)
    assert created.id is not None
    assert created.login == "test-login"


@pytest.mark.asyncio
async def test_get_user(session):
    user = make_user()
    await UserRepository.create_user(session, user)

    fetched = await UserRepository.get_user(session, user.id)
    assert fetched is not None
    assert fetched.id == user.id


@pytest.mark.asyncio
async def test_get_user_not_exists(session):
    fetched = await UserRepository.get_user(session, uuid.uuid4())
    assert fetched is None


@pytest.mark.asyncio
async def test_get_all_users(session):
    users = [make_user(), make_user()]
    for u in users:
        await UserRepository.create_user(session, u)
    all_users = await UserRepository.get_all_users(session)
    assert len(all_users) == 2


@pytest.mark.asyncio
async def test_lock_user_success(session):
    user = make_user()
    await UserRepository.create_user(session, user)
    locked = await UserRepository.lock_user(session, user.id)
    assert locked is not None
    assert locked.locktime is not None
    assert locked.is_locked()


@pytest.mark.asyncio
async def test_lock_user_already_locked(session):
    user = make_user()
    await UserRepository.create_user(session, user)
    user.locktime = datetime.now(timezone.utc) + timedelta(minutes=15)
    await session.flush()
    locked = await UserRepository.lock_user(session, user.id)
    assert locked is None


@pytest.mark.asyncio
async def test_unlock_user(session):
    user = make_user()
    await UserRepository.create_user(session, user)
    await UserRepository.lock_user(session, user.id)
    unlocked = await UserRepository.unlock_user(session, user.id)
    assert unlocked.locktime is None
