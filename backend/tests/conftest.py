"""Pytest fixtures for isolated async database and HTTPX API testing."""

from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.rate_limit import auth_rate_limiter
from app.db.base import Base
from app.db.session import create_engine_from_url, get_db
from app.main import create_app


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> None:
    """Ensure each test starts with a clean rate-limiter state."""
    auth_rate_limiter.reset()


@pytest.fixture
async def db_session(tmp_path) -> AsyncGenerator[AsyncSession, None]:
    """Provide a clean, isolated SQLite database session per test."""
    db_file = tmp_path / "test_studentflow.db"
    engine = create_engine_from_url(f"sqlite+aiosqlite:///{db_file}")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an HTTPX AsyncClient wired to the FastAPI app with overridden DB."""
    app = create_app()

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


async def register_and_login(
    client: AsyncClient,
    *,
    email: str = "student@example.com",
    password: str = "StrongPass123",
    full_name: str = "Test Student",
    timezone: str = "UTC",
) -> dict[str, str]:
    """Helper to register a user, log in, and return Authorization headers."""
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": full_name,
            "timezone": timezone,
        },
    )
    assert reg_resp.status_code == 201, reg_resp.text

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_resp.status_code == 200, login_resp.text
    tokens = login_resp.json()
    return {
        "Authorization": f"Bearer {tokens['access_token']}",
        "X-Refresh-Token": tokens["refresh_token"],
    }
