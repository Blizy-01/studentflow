# Architecture Overview — StudentFlow

**Tagline:** *The open-source engine for student productivity.*

StudentFlow is designed as an **API-first, modular monorepo** where the backend is an independent, reusable productivity engine and the frontend dashboard is a reference client consuming `/api/v1/`.

---

## 1. Monorepo Structure

```text
studentflow/
├── backend/
│   ├── alembic/
│   │   └── versions/             # Database schema migrations
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       └── endpoints/    # FastAPI route handlers (HTTP layer only)
│   │   ├── core/                 # Settings, security (JWT/Argon2), exceptions
│   │   ├── db/                   # Engine, async session factory, base model
│   │   ├── models/               # SQLAlchemy 2 ORM models
│   │   ├── repositories/         # Data access & query layer
│   │   ├── schemas/              # Pydantic v2 request/response schemas
│   │   └── services/             # Domain & business logic layer
│   └── tests/
│       ├── unit/                 # Pure service & domain logic tests
│       └── integration/          # End-to-end HTTPX API & DB tests
├── frontend/
│   ├── public/
│   └── src/
│       ├── api/                  # Typed Axios/Fetch client & token refresh
│       ├── components/           # Reusable UI primitives
│       ├── features/             # Domain modules (auth, tasks, study, habits, goals, analytics)
│       ├── hooks/                # Shared React hooks
│       ├── layouts/              # App shell, responsive sidebar, auth layout
│       ├── pages/                # Route-level page components
│       ├── types/                # Shared TypeScript interfaces
│       └── utils/                # Formatting, date/timezone helpers
├── docs/
│   ├── SRS.md                    # Software Requirements Specification
│   ├── ARCHITECTURE.md           # This document
│   ├── CONVENTIONS.md            # Coding & workflow conventions
│   └── API.md                    # Developer API guide (Phase 5)
├── .env.example                  # Environment variable template
├── .gitignore
├── LICENSE                       # MIT License
└── README.md
```

---

## 2. Backend Layered Architecture

The backend enforces strict separation of concerns so business logic is testable without HTTP and reusable across endpoints or background jobs.

```mermaid
flowchart LR
    Client["External Client / Dashboard"] --> Router["API Endpoints (/api/v1/*)"]
    Router --> Schema["Pydantic v2 Schemas (Validation)"]
    Router --> Service["Service Layer (Business Logic & AuthZ)"]
    Service --> Repo["Repository Layer (SQLAlchemy 2 Queries)"]
    Repo --> DB[("PostgreSQL / SQLite")]
```

- **Endpoints (`api/v1/endpoints/`):** Parse request parameters, inject `current_user` and service dependencies, and return serialized schemas. Zero business logic or raw SQL.
- **Schemas (`schemas/`):** Define strict input/output contracts, field constraints, and OpenAPI examples.
- **Services (`services/`):** Implement domain rules (e.g., streak calculations, duration validation, goal progress, token rotation) and verify resource ownership.
- **Repositories (`repositories/`):** Encapsulate SQLAlchemy 2 queries with mandatory `owner_id` filtering for user-owned resources.
- **Models (`models/`):** Define normalized tables, UUID primary keys, foreign keys, indexes, and database-level constraints.

---

## 3. Authentication & Token Lifecycle

StudentFlow uses stateless **short-lived JWT access tokens** paired with **persisted, revocable refresh tokens** (stored as SHA-256 hashes in the `refresh_tokens` table).

```mermaid
sequenceDiagram
    participant U as User / Client
    participant API as FastAPI Auth Endpoint
    participant DB as Database

    U->>API: POST /api/v1/auth/login (email, password)
    API->>DB: Verify user & Argon2 password hash
    API->>DB: Store hashed refresh token (jti, expires_at)
    API-->>U: 200 OK (access_token, refresh_token)

    U->>API: GET /api/v1/tasks (Authorization: Bearer access_token)
    API-->>U: 200 OK (user tasks)

    U->>API: POST /api/v1/auth/refresh (refresh_token)
    API->>DB: Verify token not expired/revoked & rotate
    API->>DB: Revoke old token, store new hashed refresh token
    API-->>U: 200 OK (new access_token, new refresh_token)

    U->>API: POST /api/v1/auth/logout (refresh_token)
    API->>DB: Mark refresh token revoked_at = NOW()
    API-->>U: 204 No Content
```

---

## 4. Database Architecture & Entity Relationships

All tables use **UUID** primary keys, **UTC** `created_at` and `updated_at` timestamps, foreign-key constraints, and composite indexes on `(owner_id, ...)` to support fast, isolated queries.

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : "has"
    USERS ||--o{ TASKS : "owns"
    USERS ||--o{ STUDY_SESSIONS : "logs"
    USERS ||--o{ HABITS : "tracks"
    HABITS ||--o{ HABIT_COMPLETIONS : "records"
    USERS ||--o{ GOALS : "sets"
    GOALS ||--o{ GOAL_MILESTONES : "contains"

    USERS {
        uuid id PK
        string email UK
        string hashed_password
        string full_name
        string timezone
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    REFRESH_TOKENS {
        uuid id PK
        uuid user_id FK
        string token_hash UK
        datetime expires_at
        datetime revoked_at
        datetime created_at
    }

    TASKS {
        uuid id PK
        uuid owner_id FK
        string title
        text description
        string priority
        string status
        string category
        datetime due_date
        datetime completed_at
        datetime created_at
        datetime updated_at
    }

    STUDY_SESSIONS {
        uuid id PK
        uuid owner_id FK
        string subject
        text notes
        datetime started_at
        datetime ended_at
        int duration_minutes
        datetime created_at
        datetime updated_at
    }

    HABITS {
        uuid id PK
        uuid owner_id FK
        string title
        text description
        string frequency_type
        json target_days
        int target_per_week
        boolean is_archived
        datetime created_at
        datetime updated_at
    }

    HABIT_COMPLETIONS {
        uuid id PK
        uuid habit_id FK
        uuid owner_id FK
        date completed_date
        datetime created_at
    }

    GOALS {
        uuid id PK
        uuid owner_id FK
        string title
        text description
        date target_date
        string status
        datetime created_at
        datetime updated_at
    }

    GOAL_MILESTONES {
        uuid id PK
        uuid goal_id FK
        string title
        boolean is_completed
        datetime completed_at
        int position
        datetime created_at
        datetime updated_at
    }
```

### Key Integrity & Cascade Rules
- Deleting a `User` cascades to `RefreshTokens`, `Tasks`, `StudySessions`, `Habits` (and `HabitCompletions`), and `Goals` (and `GoalMilestones`).
- `HabitCompletions` enforces `UNIQUE (habit_id, completed_date)` so a habit cannot be double-counted on the same local calendar day.
- `StudySessions` enforces `CHECK (duration_minutes > 0)` and `ended_at > started_at` when both timestamps are present.
- All user-scoped queries filter by `owner_id == current_user.id` so cross-user access returns `404` or `403` without leaking existence.

---

## 5. Timezone & UTC Strategy

1. **Storage:** Every `DateTime` column is timezone-aware and stored in **UTC**.
2. **User Preference:** Each user stores an IANA timezone string (e.g., `UTC`, `America/New_York`, `Europe/London`, `Africa/Lagos`), validated via Python's `zoneinfo.ZoneInfo`.
3. **Boundary Calculations:** Daily study summaries, habit completion dates (`completed_date`), streak continuity, and analytics date buckets convert UTC timestamps into the user's configured timezone before grouping by calendar day.

---

## 6. Frontend Architecture

- **State Management:** Server state via **TanStack Query**; authentication session state in a lightweight React Context + in-memory/storage token lifecycle with automatic silent refresh.
- **Forms & Validation:** **React Hook Form** + **Zod** schemas aligned with backend Pydantic constraints.
- **Visualizations:** **Recharts** consuming real `/api/v1/analytics/*` and `/api/v1/study-sessions/summary` payloads.
- **UI System:** Tailwind CSS with a restrained blue-led palette, white/slate-50 surfaces, responsive sidebar navigation, and consistent loading, empty, error, and confirmation patterns.
