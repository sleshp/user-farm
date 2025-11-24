import uuid

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from src.database import get_session
from src.main import app
from src.services.user_service import UserService


@pytest.fixture(autouse=True)
def patch_password_hashing(monkeypatch):
    def fake_hash(pwd: str) -> str:
        return "hashed-" + pwd

    def fake_verify(plain: str, hashed: str) -> bool:
        return hashed == "hashed-" + plain

    monkeypatch.setattr(UserService, "hash_password", staticmethod(fake_hash))
    monkeypatch.setattr(UserService, "verify_password", staticmethod(fake_verify))


@pytest.fixture
def override_get_session(session):
    async def _override():
        yield session

    app.dependency_overrides[get_session] = _override
    yield
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def client(override_get_session):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_get_users_empty(client):
    resp = await client.get("/api/users/")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_create_user(client):
    payload = {
        "login": "john",
        "password": "12345678",
        "project_id": str(uuid.uuid4()),
        "env": "prod",
        "domain": "regular",
    }

    resp = await client.post("/api/users/", json=payload)
    assert resp.status_code == 201
    data = resp.json()

    assert data["login"] == "john"
    assert data["env"] == "prod"
    assert data["domain"] == "regular"
    assert "id" in data
    assert "created_at" in data
    assert data["locktime"] is None


@pytest.mark.asyncio
async def test_get_users_non_empty(client):
    payload = {
        "login": "alice",
        "password": "12345678",
        "project_id": str(uuid.uuid4()),
        "env": "stage",
        "domain": "canary",
    }

    resp_create = await client.post("/api/users/", json=payload)
    assert resp_create.status_code == 201

    resp = await client.get("/api/users/")
    assert resp.status_code == 200
    users = resp.json()
    assert len(users) == 1
    assert users[0]["login"] == "alice"
    assert users[0]["env"] == "stage"
    assert users[0]["domain"] == "canary"


@pytest.mark.asyncio
async def test_lock_user_success(client):
    payload = {
        "login": "test",
        "password": "12345678",
        "project_id": str(uuid.uuid4()),
        "env": "prod",
        "domain": "regular",
    }
    r = await client.post("/api/users/", json=payload)
    assert r.status_code == 201
    user_id = r.json()["id"]
    resp = await client.patch(f"/api/users/{user_id}/lock")

    assert resp.status_code == 200
    assert resp.json()["locktime"] is not None


@pytest.mark.asyncio
async def test_lock_user_not_found(client):
    resp = await client.patch(f"/api/users/{uuid.uuid4()}/lock")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "User not found"


@pytest.mark.asyncio
async def test_unlock_user_success(client):
    payload = {
        "login": "bob",
        "password": "12345678",
        "project_id": str(uuid.uuid4()),
        "env": "stage",
        "domain": "regular",
    }

    r = await client.post("/api/users/", json=payload)
    assert r.status_code == 201
    user_id = r.json()["id"]
    r_lock = await client.patch(f"/api/users/{user_id}/lock")
    assert r_lock.status_code == 200
    resp = await client.patch(f"/api/users/{user_id}/unlock")
    assert resp.status_code == 200
    assert resp.json()["locktime"] is None


@pytest.mark.asyncio
async def test_unlock_user_not_found(client):
    resp = await client.patch(f"/api/users/{uuid.uuid4()}/unlock")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "User not found"
