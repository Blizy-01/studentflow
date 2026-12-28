# StudentFlow REST API Documentation (`/api/v1/`)

**Base URL (Local):** `http://localhost:8000/api/v1`  
**Interactive Docs:**  
- Swagger UI: `http://localhost:8000/docs`  
- ReDoc: `http://localhost:8000/redoc`  
- OpenAPI JSON: `http://localhost:8000/openapi.json`

---

## 1. Authentication

StudentFlow uses **JWT Bearer Access Tokens** (default 15 minutes) paired with **revocable Refresh Tokens** (default 7 days).

Include the access token on all private endpoints:

```http
Authorization: Bearer <access_token>
```

### Register & Login Example

```bash
# 1. Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "student@example.com",
    "full_name": "Alex Rivera",
    "password": "StrongPassword123",
    "timezone": "America/New_York"
  }'

# 2. Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "student@example.com",
    "password": "StrongPassword123"
  }'
```

### Token Refresh & Logout

```bash
# Refresh (rotates refresh token; previous refresh token is revoked)
curl -X POST http://localhost:8000/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "<refresh_token>"}'

# Logout (revokes refresh token)
curl -X POST http://localhost:8000/api/v1/auth/logout \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "<refresh_token>"}'
```

---

## 2. Error Response Format

All errors return a consistent JSON envelope:

```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Task not found.",
    "details": null
  }
}
```

Common codes:
- `UNAUTHORIZED` (`401`): Missing, expired, or invalid token / credentials.
- `FORBIDDEN` (`403`): Authenticated user lacks permission.
- `RESOURCE_NOT_FOUND` (`404`): Resource does not exist or belongs to another user.
- `CONFLICT` (`409`): Duplicate email or duplicate daily habit completion.
- `VALIDATION_ERROR` (`422`): Schema or business validation error (with `details`).

---

## 3. Pagination

List endpoints (`GET /tasks`, `GET /study-sessions`) accept:
- `page` (default `1`, min `1`)
- `page_size` (default `20`, min `1`, max `100`)

Response shape:
```json
{
  "items": [],
  "total": 42,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

---

## 4. Endpoint Reference

| Domain | Method | Path | Description |
|---|---|---|---|
| **Health** | `GET` | `/api/v1/health` | Service & DB health check |
| **Auth** | `POST` | `/api/v1/auth/register` | Create user account |
| **Auth** | `POST` | `/api/v1/auth/login` | Issue access + refresh tokens |
| **Auth** | `POST` | `/api/v1/auth/refresh` | Rotate refresh token |
| **Auth** | `POST` | `/api/v1/auth/logout` | Revoke refresh token |
| **Users** | `GET` | `/api/v1/users/me` | Get current user profile |
| **Users** | `PATCH` | `/api/v1/users/me` | Update name or IANA timezone |
| **Users** | `POST` | `/api/v1/users/me/password` | Change password & revoke sessions |
| **Tasks** | `GET` | `/api/v1/tasks` | List tasks (filter, search, sort, paginate) |
| **Tasks** | `POST` | `/api/v1/tasks` | Create task |
| **Tasks** | `GET` | `/api/v1/tasks/{task_id}` | Get task by ID |
| **Tasks** | `PATCH` | `/api/v1/tasks/{task_id}` | Update task |
| **Tasks** | `DELETE` | `/api/v1/tasks/{task_id}` | Delete task |
| **Study** | `GET` | `/api/v1/study-sessions` | List study sessions |
| **Study** | `GET` | `/api/v1/study-sessions/summary` | Total, daily, and weekly summaries |
| **Study** | `POST` | `/api/v1/study-sessions` | Log study session |
| **Study** | `GET` | `/api/v1/study-sessions/{session_id}` | Get study session |
| **Study** | `PATCH` | `/api/v1/study-sessions/{session_id}` | Update study session |
| **Study** | `DELETE` | `/api/v1/study-sessions/{session_id}` | Delete study session |
| **Habits** | `GET` | `/api/v1/habits` | List habits with streak metrics |
| **Habits** | `POST` | `/api/v1/habits` | Create habit (`daily`, `weekly`, `custom_days`) |
| **Habits** | `GET` | `/api/v1/habits/{habit_id}` | Get habit & metrics |
| **Habits** | `PATCH` | `/api/v1/habits/{habit_id}` | Update habit |
| **Habits** | `DELETE` | `/api/v1/habits/{habit_id}` | Delete habit |
| **Habits** | `POST` | `/api/v1/habits/{habit_id}/completions` | Record daily completion |
| **Habits** | `DELETE` | `/api/v1/habits/{habit_id}/completions/{date}` | Remove completion |
| **Habits** | `GET` | `/api/v1/habits/{habit_id}/completions` | List completion history |
| **Goals** | `GET` | `/api/v1/goals` | List goals with milestone progress |
| **Goals** | `POST` | `/api/v1/goals` | Create goal |
| **Goals** | `GET` | `/api/v1/goals/{goal_id}` | Get goal |
| **Goals** | `PATCH` | `/api/v1/goals/{goal_id}` | Update goal |
| **Goals** | `DELETE` | `/api/v1/goals/{goal_id}` | Delete goal |
| **Goals** | `POST` | `/api/v1/goals/{goal_id}/milestones` | Add milestone |
| **Goals** | `PATCH` | `/api/v1/goals/{goal_id}/milestones/{id}` | Update / toggle milestone |
| **Goals** | `DELETE` | `/api/v1/goals/{goal_id}/milestones/{id}` | Delete milestone |
| **Analytics** | `GET` | `/api/v1/analytics/daily` | Today's productivity overview |
| **Analytics** | `GET` | `/api/v1/analytics/weekly` | Trailing 7-day summary |
| **Analytics** | `GET` | `/api/v1/analytics/monthly` | Trailing 30-day summary |
| **Analytics** | `GET` | `/api/v1/analytics/trends` | Daily time-series (`?days=14`) |
