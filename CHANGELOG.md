# Changelog

All notable changes to **StudentFlow** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-28

### Added
- Monorepo foundation with [SRS](docs/SRS.md), [Architecture](docs/ARCHITECTURE.md), [API Guide](docs/API.md), [Development Conventions](docs/CONVENTIONS.md), [Security Policy](SECURITY.md), and MIT License.
- Versioned FastAPI REST API (`/api/v1/`) with Argon2id password hashing, JWT access tokens, revocable refresh token rotation, reuse detection, and standardized error envelopes.
- Production startup guard requiring a strong `JWT_SECRET_KEY` (>= 32 chars, non-default) outside development/test environments.
- Configurable per-IP sliding-window rate limiting on `/auth/register`, `/auth/login`, and `/auth/refresh` with `TRUSTED_PROXIES` support and HTTP `429` + `Retry-After`.
- Normalized SQLAlchemy 2 models and initial Alembic migration (`a1023c7f92c7`) for Users, RefreshTokens, Tasks, StudySessions, Habits, HabitCompletions, Goals, and GoalMilestones.
- Timezone-aware habit streak & consistency calculations, study duration summaries, milestone-driven goal progress, and real-data productivity analytics.
- React + TypeScript + Tailwind CSS demonstration dashboard with TanStack Query, Recharts, React Hook Form, and Zod.
- Automated backend test suite (`pytest` + `httpx`), frontend test suite (`vitest`), and Ruff linting.
- Dockerfiles, `docker-compose.yml` (PostgreSQL 16 + Backend + Nginx Frontend), and GitHub Actions CI workflow (backend, frontend, and Docker Compose health-wait smoke test).

### Fixed
- Aligned habit completion unmarking in `HabitsPage` with the user's configured IANA timezone instead of the browser's local date.
- Unified inactive-account login error message with invalid credentials to avoid leaking account status.
