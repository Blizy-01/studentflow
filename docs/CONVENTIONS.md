# StudentFlow Development Conventions

This document establishes the coding, architectural, API, and workflow conventions for **StudentFlow**.

## 1. Repository & Branching

- **Default branch:** `main` (always deployable / passing CI).
- **Feature branches:** `feat/<scope>-<short-description>` (e.g., `feat/auth-jwt-refresh`).
- **Bug fixes:** `fix/<scope>-<short-description>`.
- **Documentation:** `docs/<short-description>`.
- **Commits:** Follow [Conventional Commits](https://www.conventionalcommits.org/):
  - `feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `refactor: ...`, `chore: ...`, `ci: ...`.

## 2. Backend Conventions (Python / FastAPI)

### Layered Architecture
Business logic must **never** live inside FastAPI route handlers. Follow strict separation of concerns:
1. **`api/v1/endpoints/`**: HTTP routing, request parsing, dependency injection, response serialization, and HTTP status codes only.
2. **`schemas/`**: Pydantic v2 request/response models and validation rules.
3. **`services/`**: Business logic, domain validation, cross-entity orchestration, and authorization checks.
4. **`repositories/`**: Database queries and persistence operations using SQLAlchemy 2 async/sync sessions.
5. **`models/`**: SQLAlchemy 2 ORM models, relationships, indexes, and constraints.
6. **`core/`**: Configuration (`pydantic-settings`), security (Argon2, JWT), logging, and custom exceptions.

### Code Style & Typing
- Full type annotations on all functions, methods, and return types.
- Use `ruff` for linting and formatting (line length 100, Python 3.12+ target).
- Docstrings on all public modules, classes, and service/repository functions.
- Never hardcode secrets, credentials, or environment-specific URLs.

### API & Error Conventions
- All application routes live under `/api/v1/`.
- Consistent JSON error envelope:
  ```json
  {
    "error": {
      "code": "RESOURCE_NOT_FOUND",
      "message": "Task not found.",
      "details": null
    }
  }
  ```
- Pagination uses `page` (1-indexed) and `page_size` (default 20, max 100), returning `items`, `total`, `page`, `page_size`, and `total_pages`.
- All timestamps are stored and returned in **UTC** (ISO 8601). User-facing date boundaries (e.g., habit streaks, daily analytics) are computed using the authenticated user's configured IANA `timezone`.

## 3. Frontend Conventions (React / TypeScript)

- **Strict TypeScript:** `strict: true` in `tsconfig.json`; no `any` unless explicitly justified.
- **Feature-based organization:** Group domain-specific components, hooks, and API clients under `src/features/<domain>/`.
- **Server state:** Managed exclusively via **TanStack Query** (`useQuery`, `useMutation`) with centralized query keys and cache invalidation.
- **Forms:** Managed via **React Hook Form** + **Zod** schemas matching backend validation rules.
- **UI & Accessibility:** Tailwind CSS with a clean blue-led palette, semantic HTML, keyboard navigation, ARIA labels where needed, and explicit loading, empty, and error states on every view.

## 4. Testing & Quality Gates

- Every backend feature requires unit tests (services/domain rules) and integration tests (HTTPX + FastAPI `TestClient`/async client) covering success, validation errors, edge cases, and cross-user isolation.
- Every frontend feature requires component/integration tests covering rendering, validation, API states, and user interactions.
- A feature is not complete until its tests pass.
