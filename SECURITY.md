# Security Policy & Posture

## Supported Versions

| Version | Supported |
|---|---|
| `0.1.x` (main) | Yes |

## Reporting a Vulnerability

If you discover a security vulnerability in StudentFlow (such as authentication bypass, cross-user data leakage, or injection), please **do not** open a public GitHub issue.

Instead, please report it privately to the repository maintainer (`Blizy-01`) via GitHub Security Advisories on `Blizy-01/studentflow` with:
- A clear description of the vulnerability and affected endpoint/component.
- Steps to reproduce or a proof-of-concept.
- Potential impact assessment.

---

## Security Architecture & Known Limitations (v0.1.0)

### 1. JWT Configuration
- In `APP_ENV=development` or `test`, a convenient local development secret is permitted.
- In any non-development environment (e.g., `APP_ENV=production`), application startup **fails fast** if `JWT_SECRET_KEY` is missing, matches a known placeholder, or is shorter than 32 characters.

### 2. Authentication Rate Limiting & Trusted Proxies
- `/api/v1/auth/register`, `/api/v1/auth/login`, and `/api/v1/auth/refresh` enforce a configurable sliding-window rate limit (`AUTH_RATE_LIMIT_REQUESTS` per `AUTH_RATE_LIMIT_WINDOW_SECONDS`), returning HTTP `429` with `Retry-After`.
- By default, `X-Forwarded-For` is **ignored** to prevent IP spoofing. Set `TRUSTED_PROXIES` to a comma-separated list of reverse-proxy IPs when deploying behind Nginx, Caddy, or a cloud load balancer.
- **Limitation:** The built-in rate limiter is in-memory per process. Multi-worker or multi-instance deployments should use an upstream proxy/WAF or a shared Redis-backed limiter.

### 3. Token Storage & XSS Exposure (Frontend SPA)
- The demonstration React SPA stores `access_token` and `refresh_token` in browser `localStorage` (`frontend/src/api/client.ts`).
- **This does not protect against Cross-Site Scripting (XSS):** if malicious JavaScript executes in the origin, it can read tokens from `localStorage`.
- **Future Hardening:** Migrating refresh tokens (and/or access tokens) to `HttpOnly`, `Secure`, `SameSite=Lax` cookies with CSRF protection is recommended for hardened production web deployments.

### 4. Refresh Token Rotation & Reuse Detection
- Refresh tokens are stored as SHA-256 hashes in the database and rotated on every `/api/v1/auth/refresh` call.
- Presenting an already-revoked refresh token triggers reuse detection and revokes all active refresh tokens for that user.

### 5. Additional Known Limitations
- `POST /api/v1/auth/register` returns `409 Conflict` for duplicate emails, which can indicate whether an email is registered (mitigated by rate limiting).
- Email verification and password-reset-by-email flows are not implemented in v0.1.0.
