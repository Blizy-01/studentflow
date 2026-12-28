# StudentFlow

**The open-source engine for student productivity.**

StudentFlow is a production-minded, API-first student productivity platform. It provides a reusable, versioned REST API (`/api/v1/`) that developers can integrate into custom applications, paired with a demonstration web dashboard built on top of the exact same public API.

---

## Problem Statement

Student productivity tools are often locked inside proprietary apps or built as tightly coupled prototypes where business logic, streak calculations, and analytics cannot be reused. Developers building campus portals, study companions, or academic planners end up re-implementing authentication, task lifecycles, study timers, habit streaks, and goal progress from scratch.

StudentFlow solves this by offering a clean, modular, well-tested backend engine and a reference web client under the MIT license.

---

## Core Features

- **Authentication & Profiles:** Registration, login, Argon2id password hashing, short-lived JWT access tokens, revocable refresh token rotation, and user timezone preferences.
- **Task Management:** Full CRUD, priorities, statuses, categories, due dates, completion timestamps, pagination, filtering, sorting, and search.
- **Study Sessions:** Session logging with validated start/end times or durations, subject/date filtering, and daily/weekly duration summaries.
- **Habit Tracking:** Configurable frequencies, daily completion records, explicit current/longest streak calculations, and timezone-aware consistency metrics.
- **Goals & Milestones:** Goal tracking with target dates, ordered milestones, and accurate milestone-driven progress calculation.
- **Real-Data Analytics:** Daily, weekly, and monthly productivity overviews, study trends, task completion rates, habit consistency, and goal progress computed strictly from persisted user records.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL, SQLite (local/test), JWT, Argon2, Pytest, HTTPX |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, React Hook Form, Zod |
| **Infrastructure** | Git, GitHub Actions, Docker, Docker Compose, Environment-based configuration |

---

## Architecture Overview

StudentFlow uses a layered backend architecture (`Endpoints -> Schemas -> Services -> Repositories -> Models`) to keep business logic decoupled from HTTP transport and database drivers.

- [Software Requirements Specification (SRS)](docs/SRS.md)
- [Architecture & Database Design](docs/ARCHITECTURE.md)
- [Development Conventions](docs/CONVENTIONS.md)

---

## Project Status

> **Current Phase:** Phase 1 — Foundation & Specification complete.  
> Backend API implementation (Phase 2), Database Migrations (Phase 3), and Frontend Dashboard (Phase 4) are next on the roadmap.

---

## Local Setup (Foundation)

### Prerequisites
- **Python 3.12+**
- **Node.js 20+** and **npm**
- **Git**
- **Docker & Docker Compose** (optional, for containerized PostgreSQL and full-stack deployment)

### Environment Configuration
Copy the example environment file before running services:

```bash
cp .env.example .env
```

Update `JWT_SECRET_KEY` and `DATABASE_URL` in `.env` as needed. Never commit `.env` files to version control.

### Publishing to GitHub
If the remote repository (`https://github.com/Blizy-01/studentflow.git`) is empty and you are ready to push the initial foundation commit:

```bash
git add .
git commit -m "chore: initialize studentflow monorepo foundation and docs"
git push -u origin main
```

---

## Contributing

Contributions are welcome! Please review [Development Conventions](docs/CONVENTIONS.md) before opening a pull request. Full contribution guidelines (`CONTRIBUTING.md`), issue templates, and CI workflows will be finalized as part of the open-source readiness phase.

---

## License

StudentFlow is released under the [MIT License](LICENSE).
