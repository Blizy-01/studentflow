"""Security hardening tests: JWT production config, rate limiting, and token reuse."""

from types import SimpleNamespace

import pytest
from httpx import AsyncClient

from app.core.config import Settings, get_settings
from app.core.rate_limit import auth_rate_limiter, resolve_client_ip
from tests.conftest import register_and_login


def test_production_rejects_insecure_jwt_secrets() -> None:
    with pytest.raises(ValueError, match="Insecure JWT_SECRET_KEY"):
        Settings(
            APP_ENV="production",
            JWT_SECRET_KEY="change-me-in-production-use-a-long-random-secret-key",
        )

    with pytest.raises(ValueError, match="Insecure JWT_SECRET_KEY"):
        Settings(APP_ENV="production", JWT_SECRET_KEY="too-short")

    prod_ok = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="a" * 32,
    )
    assert prod_ok.APP_ENV == "production"

    dev_ok = Settings(APP_ENV="development")
    assert dev_ok.APP_ENV == "development"


def test_trusted_proxy_ip_resolution() -> None:
    req_untrusted = SimpleNamespace(
        client=SimpleNamespace(host="203.0.113.10"),
        headers={"x-forwarded-for": "198.51.100.5"},
    )
    assert resolve_client_ip(req_untrusted, ["10.0.0.1"]) == "203.0.113.10"  # type: ignore[arg-type]

    req_trusted = SimpleNamespace(
        client=SimpleNamespace(host="10.0.0.1"),
        headers={"x-forwarded-for": "198.51.100.5, 10.0.0.1"},
    )
    assert resolve_client_ip(req_trusted, ["10.0.0.1"]) == "198.51.100.5"  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_auth_rate_limiting_returns_429(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AUTH_RATE_LIMIT_REQUESTS", "2")
    monkeypatch.setenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60")
    get_settings.cache_clear()
    auth_rate_limiter.reset()

    try:
        for _ in range(2):
            resp = await client.post(
                "/api/v1/auth/login",
                json={"email": "nobody@example.com", "password": "WrongPassword1"},
            )
            assert resp.status_code == 401
            assert resp.json()["error"]["message"] == "Invalid email or password."

        limited = await client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "WrongPassword1"},
        )
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
        assert "Retry-After" in limited.headers
    finally:
        monkeypatch.delenv("AUTH_RATE_LIMIT_REQUESTS", raising=False)
        monkeypatch.delenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", raising=False)
        get_settings.cache_clear()
        auth_rate_limiter.reset()


@pytest.mark.asyncio
async def test_refresh_token_reuse_revokes_all_user_sessions(client: AsyncClient) -> None:
    headers = await register_and_login(client, email="reuse@example.com")
    old_refresh = headers["X-Refresh-Token"]

    # Rotate once -> produces newer_refresh
    r1 = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert r1.status_code == 200
    newer_refresh = r1.json()["refresh_token"]

    # Replaying old_refresh triggers reuse detection -> revokes all user refresh tokens
    r_reuse = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert r_reuse.status_code == 401

    # Even newer_refresh is now revoked
    r_newer = await client.post("/api/v1/auth/refresh", json={"refresh_token": newer_refresh})
    assert r_newer.status_code == 401
