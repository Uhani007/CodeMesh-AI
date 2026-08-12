# CodeMesh P0 Foundation

Lightweight runnable MVP foundation for CodeMesh P0: FastAPI, PostgreSQL/SQLAlchemy, JWT email/password auth, protected organization/repository routes, and baseline models for users, organizations, members, repositories, and analysis jobs.

## Run

```bash
cp .env.example .env
docker compose up -d
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Auth flow

1. `POST /api/auth/signup` with JSON `{ "email": "user@example.com", "password": "password123" }`
2. `POST /api/auth/login` as form data with `username=user@example.com&password=password123`
3. Use `Authorization: Bearer <access_token>` for protected routes.

## Organizations, roles & multi-tenancy

Every organization has exactly one **owner** (its creator). Members are scoped
to an organization and hold one role:

| Role       | Capabilities                                             |
|------------|----------------------------------------------------------|
| `OWNER`    | Full access (only one, set at creation)                  |
| `ADMIN`    | Manage members, manage/analyze/view repositories, update org |
| `DEVELOPER`| View & analyze repositories, view org/members            |
| `VIEWER`   | Read-only access to org, members, repositories           |

Roles and permissions live in `backend/app/core/roles.py`; enforcement is
centralized in `backend/app/services/membership.py`.

**Multi-tenant isolation:** every organization-scoped query goes through
`require_permission(...)`, which first verifies the caller is a member of the
target organization. Non-members receive `404` (so another tenant's existence
is never leaked), and members lacking the required permission receive `403`.

### Organization & member endpoints

- `POST /api/organizations` — create org (caller becomes OWNER)
- `GET /api/organizations` — list orgs the caller belongs to
- `GET /api/organizations/{id}` — view org (members only)
- `PATCH /api/organizations/{id}` — update name (OWNER/ADMIN)
- `GET /api/organizations/{id}/members` — list members
- `POST /api/organizations/{id}/members` — add existing user by email + role (OWNER/ADMIN)
- `PATCH /api/organizations/{id}/members/{member_id}` — change a member's role (OWNER/ADMIN)
- `DELETE /api/organizations/{id}/members/{member_id}` — remove a member (OWNER/ADMIN)

The owner's role cannot be changed or removed via the API.

## Tests

```bash
cd backend
pytest
```

Covers the health check, role/permission matrix, and multi-tenant isolation.

## Scope

This phase implements the organization/membership models with roles and
multi-tenant enforcement. It intentionally excludes GitHub OAuth, AI, RAG,
graph, scanner, and repository analysis execution (deferred to later phases).
