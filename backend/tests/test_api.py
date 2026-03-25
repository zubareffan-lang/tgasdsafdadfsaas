"""
tests/test_api.py — Integration tests for the FastAPI app
Run with: pytest tests/ -v
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from main import app
from app.db.session import get_db, Base

# ── Use an in-memory SQLite DB for tests ─────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine_test = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(engine_test, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


# ── Auth tests ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    # Register
    resp = await client.post("/api/v1/auth/register", json={
        "email": "test@example.com",
        "password": "securepass123",
        "full_name": "Test User",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data

    # Login
    resp = await client.post("/api/v1/auth/token", data={
        "username": "test@example.com",
        "password": "securepass123",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {"email": "dup@example.com", "password": "password123"}
    await client.post("/api/v1/auth/register", json=payload)
    resp = await client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={
        "email": "u@example.com", "password": "rightpass123"
    })
    resp = await client.post("/api/v1/auth/token", data={
        "username": "u@example.com", "password": "wrongpass"
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "me@example.com", "password": "password123", "full_name": "Me"
    })
    token = reg.json()["access_token"]
    resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"


# ── Protected endpoint tests ──────────────────────────────────

@pytest.mark.asyncio
async def test_accounts_requires_auth(client: AsyncClient):
    resp = await client.get("/api/v1/accounts/")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_list_accounts_empty(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "acc@example.com", "password": "password123"
    })
    token = reg.json()["access_token"]
    resp = await client.get("/api/v1/accounts/", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_add_and_list_proxy(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "proxy@example.com", "password": "password123"
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Add proxy
    resp = await client.post("/api/v1/accounts/proxies", json={
        "protocol": "socks5", "host": "1.2.3.4", "port": 1080, "label": "Test"
    }, headers=headers)
    assert resp.status_code == 201
    proxy_id = resp.json()["id"]

    # List proxies
    resp = await client.get("/api/v1/accounts/proxies", headers=headers)
    assert resp.status_code == 200
    proxies = resp.json()
    assert len(proxies) == 1
    assert proxies[0]["id"] == proxy_id

    # Delete proxy
    resp = await client.delete(f"/api/v1/accounts/proxies/{proxy_id}", headers=headers)
    assert resp.status_code == 200
    resp = await client.get("/api/v1/accounts/proxies", headers=headers)
    assert resp.json() == []


@pytest.mark.asyncio
async def test_list_channels_empty(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "ch@example.com", "password": "password123"
    })
    token = reg.json()["access_token"]
    resp = await client.get("/api/v1/channels/", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_create_and_list_tasks_requires_valid_account(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "task@example.com", "password": "password123"
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Try creating task with non-existent account
    resp = await client.post("/api/v1/automation/tasks", json={
        "account_id": "00000000-0000-0000-0000-000000000000",
        "channel_id": "00000000-0000-0000-0000-000000000001",
        "task_type": "comment",
        "persona": "friendly",
    }, headers=headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
