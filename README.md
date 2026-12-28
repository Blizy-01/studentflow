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

> **Version 0.1.0** — Core REST API (`/api/v1/`), Alembic migrations, React/TypeScript dashboard, automated test suites (`pytest`, `vitest`), Docker Compose configuration, and GitHub Actions CI are implemented.

---

## Local Setup

### Prerequisites
- **Python 3.12+** (tested with Python 3.13.9)
- **Node.js 20+** and **npm**
- **Git**
- **Docker & Docker Compose** (optional, for containerized PostgreSQL + full-stack deployment)

### 1. Environment Configuration
Copy the example environment file before running services:

```bash
cp .env.example .env
```

Update `JWT_SECRET_KEY` and `DATABASE_URL` in `.env` as needed. Never commit `.env` files to version control.

### 2. Backend Setup (FastAPI + SQLite/PostgreSQL)

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **API Guide:** [docs/API.md](docs/API.md)
- **Run Backend Tests:** `pytest -v`

### 3. Frontend Setup (React + Vite + Tailwind)

```bash
cd frontend
npm install
npm run dev
```

- **Dashboard:** `http://localhost:5173`
- **Run Frontend Tests:** `npm test`
- **Production Build:** `npm run build`

### 4. Docker Compose Setup

> **Note:** `docker-compose.yml` is configured for PostgreSQL 16 + FastAPI + Nginx/React and is validated in GitHub Actions CI (`ubuntu-latest`). Ensure Docker Engine and Docker Compose v2 are installed locally before running:

```bash
docker compose up --build
```

- **Frontend:** `http://localhost:3000`
- **Backend API:** `http://localhost:8000/api/v1/health`

### Publishing to GitHub
If the remote repository (`https://github.com/Blizy-01/studentflow.git`) is empty and you are ready to push:

```bash
git add .
git commit -m "feat: initial studentflow platform release v0.1.0"
git push -u origin main
```

---

## Contributing & Security

- [Contributing Guide](CONTRIBUTING.md)
- [Development Conventions](docs/CONVENTIONS.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

---

## License

StudentFlow is released under the [MIT License](LICENSE).
