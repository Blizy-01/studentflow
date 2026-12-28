# Changelog

All notable changes to **StudentFlow** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-28

### Added
- Monorepo foundation, SRS (`docs/SRS.md`), Architecture (`docs/ARCHITECTURE.md`), API guide (`docs/API.md`), and MIT License.
- Versioned FastAPI REST API (`/api/v1/`) with Argon2id password hashing, JWT access tokens, and revocable refresh token rotation.
- Normalized SQLAlchemy 2 models and initial Alembic migration for Users, RefreshTokens, Tasks, StudySessions, Habits, HabitCompletions, Goals, and GoalMilestones.
- Timezone-aware habit streak & consistency calculations, study duration summaries, milestone-driven goal progress, and real-data productivity analytics.
- React + TypeScript + Tailwind CSS demonstration dashboard with TanStack Query, Recharts, React Hook Form, and Zod.
- Dockerfiles, `docker-compose.yml`, and GitHub Actions CI workflow.
