# Contributing to StudentFlow

Thank you for your interest in contributing to **StudentFlow**!

## Getting Started

1. Fork the repository (`Blizy-01/studentflow`) and clone your fork.
2. Review [Development Conventions](docs/CONVENTIONS.md) and [Architecture Overview](docs/ARCHITECTURE.md).
3. Copy `.env.example` to `.env` and configure local settings.

### Backend Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
pytest -v
```

### Frontend Setup
```bash
cd frontend
npm install
npm test
npm run dev
```

## Pull Request Process

- Create a feature branch from `main` (`feat/<scope>-<description>` or `fix/<scope>-<description>`).
- Keep business logic in `backend/app/services/` and data access in `backend/app/repositories/`.
- Add unit and integration tests for every backend change, and component tests for frontend changes.
- Ensure `ruff check app tests`, `pytest`, `npm test`, and `npm run build` pass before opening a PR.
- Use Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
