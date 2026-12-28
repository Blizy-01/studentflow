"""Integration tests for authentication, token rotation, logout, and user profile."""

import pytest
from httpx import AsyncClient

from tests.conftest import register_and_login


@pytest.mark.asyncio
async def test_register_validation_and_duplicate_conflict(client: AsyncClient) -> None:
    # Weak password rejected
    bad_pw = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "a@example.com",
            "full_name": "Alice",
            "password": "weak",
            "timezone": "UTC",
        },
    )
    assert bad_pw.status_code == 422
    assert bad_pw.json()["error"]["code"] == "VALIDATION_ERROR"

    # Invalid timezone rejected
    bad_tz = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "a@example.com",
            "full_name": "Alice",
            "password": "StrongPassword1",
            "timezone": "Mars/Olympus",
        },
    )
    assert bad_tz.status_code == 422

    # Valid registration succeeds
    ok = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "full_name": "Alice Student",
            "password": "StrongPassword1",
            "timezone": "America/New_York",
        },
    )
    assert ok.status_code == 201
    assert ok.json()["email"] == "alice@example.com"
    assert "hashed_password" not in ok.json()

    # Duplicate email fails with 409
    dup = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "full_name": "Alice Clone",
            "password": "StrongPassword1",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "CONFLICT"


@pytest.mark.asyncio
async def test_login_refresh_rotation_and_logout(client: AsyncClient) -> None:
    headers = await register_and_login(client, email="bob@example.com")
    refresh_token = headers["X-Refresh-Token"]

    # Wrong password rejected
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword1"},
    )
    assert bad_login.status_code == 401

    # Refresh token rotation
    ref_resp = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert ref_resp.status_code == 200
    new_tokens = ref_resp.json()
    assert new_tokens["refresh_token"] != refresh_token

    # Reusing rotated refresh token fails
    reuse_resp = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert reuse_resp.status_code == 401

    # Logout revokes the new refresh token
    logout_resp = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout_resp.status_code == 204

    after_logout = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert after_logout.status_code == 401


@pytest.mark.asyncio
async def test_protected_routes_and_profile_and_password_change(client: AsyncClient) -> None:
    # Unauthenticated access rejected
    unauth = await client.get("/api/v1/users/me")
    assert unauth.status_code == 401

    headers = await register_and_login(client, email="carol@example.com")
    auth_only = {"Authorization": headers["Authorization"]}

    me = await client.get("/api/v1/users/me", headers=auth_only)
    assert me.status_code == 200
    assert me.json()["email"] == "carol@example.com"

    updated = await client.patch(
        "/api/v1/users/me",
        json={"full_name": "Carol Updated", "timezone": "Europe/London"},
        headers=auth_only,
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Carol Updated"
    assert updated.json()["timezone"] == "Europe/London"

    # Change password
    pw_change = await client.post(
        "/api/v1/users/me/password",
        json={
            "current_password": "StrongPass123",
            "new_password": "NewStrongPass456",
        },
        headers=auth_only,
    )
    assert pw_change.status_code == 204

    # Old refresh token was revoked on password change
    old_ref = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": headers["X-Refresh-Token"]},
    )
    assert old_ref.status_code == 401

    # Login with new password succeeds
    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "carol@example.com", "password": "NewStrongPass456"},
    )
    assert new_login.status_code == 200
