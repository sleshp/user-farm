import uuid

import pytest

from src.exceptions import UserAlreadyLockedError, UserNotFoundError
from src.models.user_model import DomainType, EnvType, User
from src.schemas.user_schema import UserCreateSchema
from src.services.user_service import UserService


def make_schema() -> UserCreateSchema:
    return UserCreateSchema(
        login="test",
        password="12345678999",
        project_id=uuid.uuid4(),
        env=EnvType.prod,
        domain=DomainType.regular,
    )


@pytest.fixture(autouse=True)
def patch_password_hashing(monkeypatch):
    def fake_hash(password: str) -> str:
        return f"hashed-{password}"

    def fake_verify(plain: str, hashed: str) -> bool:
        return hashed == f"hashed-{plain}"

    monkeypatch.setattr(UserService, "hash_password", staticmethod(fake_hash))
    monkeypatch.setattr(UserService, "verify_password", staticmethod(fake_verify))


def test_hash_password():
    raw = "mypassword"
    hashed = UserService.hash_password(raw)
    assert hashed != raw
    assert hashed.startswith("hashed-")


def test_verify_password():
    raw = "mypassword"
    hashed = UserService.hash_password(raw)
    assert UserService.verify_password(raw, hashed) is True
    assert UserService.verify_password("wrong", hashed) is False


@pytest.mark.asyncio
async def test_create_user(session):
    schema = make_schema()
    created = await UserService.create_user(session, schema)
    assert created.id is not None
    assert created.login == schema.login
    assert created.password != schema.password
    assert UserService.verify_password(schema.password, created.password)


@pytest.mark.asyncio
async def test_get_all_users(session):
    await UserService.create_user(session, make_schema())
    await UserService.create_user(session, make_schema())

    users = await UserService.get_all_users(session)
    assert len(users) == 2
    assert isinstance(users[0], User)


@pytest.mark.asyncio
async def test_lock_user_success(session):
    created = await UserService.create_user(session, make_schema())
    locked = await UserService.lock_user(session, created.id)
    assert locked.locktime is not None
    assert locked.is_locked() is True


@pytest.mark.asyncio
async def test_lock_user_not_found(session):
    with pytest.raises(UserNotFoundError):
        await UserService.lock_user(session, uuid.uuid4())


@pytest.mark.asyncio
async def test_lock_user_already_locked(session):
    created = await UserService.create_user(session, make_schema())
    await UserService.lock_user(session, created.id)
    with pytest.raises(UserAlreadyLockedError):
        await UserService.lock_user(session, created.id)


@pytest.mark.asyncio
async def test_unlock_user_success(session):
    created = await UserService.create_user(session, make_schema())
    await UserService.lock_user(session, created.id)

    unlocked = await UserService.unlock_user(session, created.id)
    assert unlocked.locktime is None


@pytest.mark.asyncio
async def test_unlock_user_not_found(session):
    with pytest.raises(UserNotFoundError):
        await UserService.unlock_user(session, uuid.uuid4())
