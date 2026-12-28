# Software Requirements Specification (SRS) — StudentFlow

**Version:** 1.0.0  
**Status:** Active (v0.1.0 Release)  
**Repository:** `Blizy-01/studentflow`  
**License:** MIT  

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, security, and data requirements for **StudentFlow** — *the open-source engine for student productivity*. It serves as the authoritative reference for backend architects, frontend developers, QA engineers, and open-source contributors.

### 1.2 Scope
StudentFlow is a production-minded, API-first productivity platform consisting of:
1. **A reusable, versioned REST API (`/api/v1/`)** built with Python and FastAPI that provides authentication, task management, study session tracking, habit & streak tracking, goal & milestone management, and real-data productivity analytics.
2. **A demonstration web dashboard** built with React, TypeScript, and Tailwind CSS that consumes the exact same public REST API external developers integrate with.

### 1.3 Target Audience & Personas
- **External Developers / Integrators:** Embed StudentFlow's backend engine into custom student portals, mobile apps, or campus tools via documented OpenAPI endpoints.
- **Students (End Users):** Manage daily tasks, log study sessions, build study habits with streaks, track academic goals, and review analytics through the web dashboard.
- **Open-Source Contributors:** Extend modules, add tests, and improve documentation using clear architectural boundaries.

---

## 2. System Overview & Constraints

- **API Versioning:** All application endpoints MUST be prefixed with `/api/v1/`.
- **Backend Stack:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL (primary/production), SQLite (lightweight local development & automated testing), JWT + Argon2id, Pytest + HTTPX.
- **Frontend Stack:** React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Recharts, React Hook Form + Zod.
- **Data Integrity Rule:** Analytics and dashboard metrics MUST be computed strictly from persisted database records belonging to the authenticated user. No synthetic or hardcoded mock analytics may be used in the application.

---

## 3. Functional Requirements

### FR-1: Authentication & User Management
| ID | Requirement | Details |
|---|---|---|
| FR-1.1 | User Registration | Register with unique email, full name, password, and optional IANA timezone (default `UTC`). Validate email format and enforce password strength (min 8 chars, mixed complexity). |
| FR-1.2 | Password Hashing | Hash passwords using **Argon2** before persistence; never store or log plaintext passwords. |
| FR-1.3 | Login & Token Issuance | Authenticate via email + password; issue short-lived JWT **access token** (e.g., 15 min) and **refresh token** (e.g., 7 days) stored/tracked server-side for revocation. |
| FR-1.4 | Token Refresh & Rotation | Exchange a valid, non-revoked refresh token for a new access/refresh token pair, revoking the previous refresh token. |
| FR-1.5 | Logout / Revocation | Invalidate the active refresh token (or all user sessions) upon logout so it cannot be reused. |
| FR-1.6 | Current User & Profile | Retrieve authenticated user profile (`GET /api/v1/users/me`) and update profile fields including name and IANA `timezone` (`PATCH /api/v1/users/me`). |
| FR-1.7 | Password Change | Change password by verifying current password, updating Argon2 hash, and revoking existing refresh tokens. |
| FR-1.8 | Endpoint Protection | All private endpoints MUST reject missing, expired, malformed, or invalid bearer tokens with HTTP `401`. |

### FR-2: Task Management
| ID | Requirement | Details |
|---|---|---|
| FR-2.1 | Task Model | Support `id` (UUID), `owner_id` (UUID), `title`, `description`, `priority` (`low`, `medium`, `high`, `urgent`), `status` (`todo`, `in_progress`, `completed`, `archived`), `category`, `due_date`, `created_at`, `updated_at`, `completed_at`. |
| FR-2.2 | Task CRUD | Create, retrieve (single & list), update, and delete tasks owned by the authenticated user. |
| FR-2.3 | Completion Lifecycle | Transitioning status to `completed` automatically sets `completed_at` (UTC); reopening clears `completed_at`. |
| FR-2.4 | Pagination, Filtering, Sorting | Support `page`, `page_size`, filtering by `status`, `priority`, `category`, `due_before`/`due_after`, text `search` (title/description), and sorting (`created_at`, `due_date`, `priority`, `status`). |

### FR-3: Study Sessions
| ID | Requirement | Details |
|---|---|---|
| FR-3.1 | Session Recording | Record study sessions with `subject`, optional `notes`, `started_at`, `ended_at`, and `duration_minutes`. |
| FR-3.2 | Duration Validation | If `started_at` and `ended_at` are provided, `ended_at` MUST be strictly after `started_at` and duration is derived/validated. Negative, zero, or mismatched durations MUST return HTTP `422`. |
| FR-3.3 | Session CRUD & Filtering | Retrieve paginated history, update details, delete sessions, and filter by `subject` and date range. |
| FR-3.4 | Duration Summaries | Calculate total study duration and generate **daily** and **weekly** study summaries grouped in the user's configured timezone. |

### FR-4: Habit Tracking
| ID | Requirement | Details |
|---|---|---|
| FR-4.1 | Habit Configuration | Create, edit, and delete habits with `title`, `description`, `frequency_type` (`daily`, `weekly`, `custom_days`), and `target_days` / `target_per_week`. |
| FR-4.2 | Completion Records | Log daily habit completions (`completed_date` in user's local timezone) with uniqueness constraint preventing duplicate completions for the same habit and local date; allow unmarking/deleting a completion. |
| FR-4.3 | Completion History | Retrieve completion history for a habit over a date range. |
| FR-4.4 | Streak Calculation Rules | Explicitly compute: **Current Streak** (consecutive scheduled periods up to today or yesterday in the user's timezone), **Longest Streak** (maximum consecutive scheduled periods ever achieved), and **Consistency Percentage** (completed scheduled days / total scheduled days since habit creation or within window). |
| FR-4.5 | Timezone Accuracy | Daily boundaries MUST be evaluated using the user's IANA timezone, handling DST transitions and UTC offsets cleanly. |

### FR-5: Goals & Milestones
| ID | Requirement | Details |
|---|---|---|
| FR-5.1 | Goal Management | Create, retrieve, update, and delete goals with `title`, `description`, `target_date`, and `status` (`not_started`, `in_progress`, `completed`, `abandoned`). |
| FR-5.2 | Milestone Management | Create, update, toggle completion (`is_completed`, `completed_at`), and delete milestones scoped to a specific owned goal. |
| FR-5.3 | Progress Calculation | Compute `progress_percentage` strictly as `(completed milestones belonging to goal / total milestones belonging to goal) * 100` (0% when 0 milestones exist). Unrelated or uncompleted milestones MUST NOT affect progress. |

### FR-6: Analytics
| ID | Requirement | Details |
|---|---|---|
| FR-6.1 | Productivity Overviews | Provide **daily**, **weekly**, and **monthly** productivity summaries scoped to the authenticated user's timezone and persisted records. |
| FR-6.2 | Domain Metrics | Compute study hours, task completion counts & rates, habit consistency rates & active streaks, and overall goal progress. |
| FR-6.3 | Productivity Trends | Provide time-series trend data (daily buckets over configurable date ranges) for dashboard charts. |

---

## 4. Non-Functional Requirements

| Category | Requirement |
|---|---|
| **Security** | Cross-user data access MUST be prevented at both service and repository layers (strict `owner_id == current_user.id` scoping). No hardcoded secrets. Rate-limiting/lockout on auth endpoints is recommended at the reverse-proxy/API-gateway layer (not enforced in-process in v0.1.0). |
| **Data Integrity** | Normalized relational schema with UUID primary keys, foreign keys, `ON DELETE CASCADE` where appropriate, `CHECK` and `UNIQUE` constraints, and Alembic migrations. |
| **API Usability** | Auto-generated OpenAPI 3.1 schema with Swagger UI (`/docs`), ReDoc (`/redoc`), request/response examples, and standardized error envelopes. |
| **Observability** | `GET /api/v1/health` endpoint verifying application and database connectivity. |
| **Accessibility & UX** | Responsive sidebar navigation, mobile-friendly views, keyboard navigation, accessible color contrast (blue-led palette on light backgrounds), and explicit loading/empty/error/confirmation states. |
| **Testability** | Automated backend suite (Pytest + HTTPX) and frontend suite covering unit, integration, validation, and edge cases. |

---

## 5. v0.1.0 Implementation Scope: Backend API vs. Dashboard UI

The **REST API (`/api/v1/`)** is the primary product and implements all core requirements above. The **demonstration dashboard (`frontend/`)** consumes the live API and intentionally exposes a streamlined UI in v0.1.0:

| Domain | Backend API (`/api/v1/`) v0.1.0 | Demonstration Dashboard UI v0.1.0 |
|---|---|---|
| **Auth & Profile** | Register, login, refresh rotation, logout revocation, `GET/PATCH /users/me`, password change | Login, register (with IANA timezone), sign out, profile & password settings |
| **Tasks** | Full CRUD, `status`, `priority`, `category`, `due_date`, `search`, `due_before`/`due_after`, sorting, pagination | Create, edit, delete, toggle completion, filter by `status`/`priority`, search, sort (`category`/`due_date` filters API-only) |
| **Study Sessions** | Full CRUD, `started_at`, `ended_at`, `duration_minutes` validation, subject/date filters, daily/weekly summaries | Log session (`duration_minutes`), filter by subject, daily bar chart, history list, delete (`ended_at`/edit UI API-only) |
| **Habits** | Full CRUD, `daily`/`weekly`/`custom_days` (`target_days`), completions, streaks, consistency % | Create (`daily`/`weekly`), toggle today's completion (timezone-aware), streak/consistency cards, delete (`custom_days`/edit UI API-only) |
| **Goals & Milestones** | Goal CRUD + `status` + `target_date`, milestone CRUD/toggle, milestone-based progress % | Create goal, add/toggle/delete milestones, view progress bars, delete goal (goal `status` selector API-only) |
| **Analytics** | Daily, weekly, monthly summaries + configurable daily trend time-series | Overview KPIs + 7-day chart; Analytics page (daily/weekly/monthly cards + 7/14/30-day trend chart) |
