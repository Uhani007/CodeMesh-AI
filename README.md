Haan. Maine tumhari GitHub repository check ki: abhi repository mein **P0 foundation** documented hai, including FastAPI, PostgreSQL/SQLAlchemy, JWT auth, organizations/members/roles, and repository/analysis-job models. ([GitHub][1])

Tum GitHub mein **`README.md`** ke liye ye content use karo. Maine jaan-bujhkar un features ko "completed" nahi likha jo repository README ke mutabiq abhi deferred hain. ([GitHub][1])

````markdown
# CodeMesh AI

## AI-Powered Repository Knowledge & Security Intelligence Platform

CodeMesh is a multi-tenant SaaS platform designed to help development teams understand, explore, and secure large codebases.

The platform connects software repositories to an intelligent knowledge layer that can analyze files, code entities, dependencies, relationships, and security information.

The long-term goal is to provide developers with a visual and AI-powered understanding of an entire repository.

---

## Current Status

### P0 Foundation — Implemented

The current version provides the core SaaS foundation:

- FastAPI backend
- PostgreSQL database
- SQLAlchemy ORM
- JWT email/password authentication
- Password hashing
- Protected API routes
- Organizations
- Organization members
- Organization roles
- Multi-tenant access control
- Repository models
- Analysis job foundation
- Frontend foundation
- Docker PostgreSQL setup
- Database migration foundation

---

## Core Concept

CodeMesh follows this architecture:

GitHub Repository
        ↓
Repository Import
        ↓
Code Indexing
        ↓
Knowledge Base
        ↓
Code Relationship Graph
        ↓
AI Understanding
        ↓
Security Intelligence
        ↓
Developer Assistant

The goal is to transform a large and unfamiliar repository into an understandable visual and searchable knowledge base.

---

## Planned Knowledge Base

For each repository, CodeMesh will build a structured representation containing:

- Files
- Modules
- Functions
- Classes
- Imports
- Dependencies
- Code relationships
- Repository metadata
- AI-generated summaries
- Security findings

Developers will be able to explore how different parts of the codebase are connected.

---

## Multi-Tenant SaaS

CodeMesh is designed around organizations.

### Structure

User
↓
Organization
↓
Members
↓
Repositories
↓
Knowledge Base

Each organization has isolated data.

Users can only access organizations and repositories where they have appropriate membership permissions.

---

## Roles

CodeMesh currently supports four organization roles:

| Role | Access |
|------|--------|
| OWNER | Full organization access |
| ADMIN | Manage members and repositories |
| DEVELOPER | View and analyze repositories |
| VIEWER | Read-only access |

Permissions are enforced on the backend.

---

## Authentication

The current P0 implementation uses:

- Email/password signup
- Password hashing
- JWT authentication
- Protected backend routes
- Current-user authentication
- Organization-level authorization

Passwords are never stored as plaintext.

---

## Technology Stack

### Frontend

- Next.js
- TypeScript
- Tailwind CSS

### Backend

- Python
- FastAPI
- SQLAlchemy
- Pydantic

### Database

- PostgreSQL

### Authentication

- JWT
- Password hashing

### Development

- Docker Compose
- Alembic

---

## Project Structure

```text
CodeMesh/
│
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── app/
│   ├── components/
│   └── lib/
│
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
````

---

## Running Locally

### 1. Clone the repository

```bash
git clone https://github.com/Uhani007/CodeMesh-AI.git
cd CodeMesh-AI
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Add the required environment variables to `.env`.

Never commit `.env` or real secrets to GitHub.

### 3. Start PostgreSQL

```bash
docker compose up -d
```

### 4. Setup backend

```bash
cd backend

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

### 5. Start FastAPI

```bash
uvicorn app.main:app --reload
```

API documentation:

```text
http://localhost:8000/docs
```

### 6. Run tests

```bash
cd backend
pytest
```

---

## Authentication Flow

### Signup

```http
POST /api/auth/signup
```

Example:

```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

### Login

```http
POST /api/auth/login
```

The API returns a JWT access token.

Use it for protected requests:

```http
Authorization: Bearer <access_token>
```

---

## Organization Management

Current organization functionality includes:

* Create organization
* List organizations
* View organization
* Update organization
* List members
* Add members
* Change member roles
* Remove members

The organization creator becomes the OWNER.

---

## Multi-Tenant Security

Every organization-scoped request is checked against the authenticated user's membership.

A user from Organization A cannot access:

* Organization B
* Organization B repositories
* Organization B files
* Organization B analysis data

This isolation is enforced at the backend/API level.

---

## Roadmap

### P0 — Foundation

* [x] Authentication
* [x] Organizations
* [x] Team members
* [x] Roles
* [x] Multi-tenancy
* [x] PostgreSQL
* [x] SQLAlchemy
* [x] Repository foundation
* [x] Analysis job foundation

### P1 — Repository Intelligence

Planned:

* [ ] GitHub OAuth
* [ ] GitHub repository import
* [ ] Repository file indexing
* [ ] Python AST analysis
* [ ] Functions and classes extraction
* [ ] Import relationships
* [ ] Knowledge Base
* [ ] Interactive code graph
* [ ] File summaries
* [ ] Repository overview
* [ ] Security findings
* [ ] AI-powered code understanding

### P2 — Repository AI Assistant

Planned:

* [ ] RAG pipeline
* [ ] Vector search
* [ ] Repository AI chat
* [ ] Codebase Q&A
* [ ] Dependency impact analysis
* [ ] Architecture explanations
* [ ] AI-assisted debugging

### Future

* [ ] Advanced security intelligence
* [ ] Usage limits
* [ ] Billing
* [ ] Production deployment
* [ ] Monitoring
* [ ] Audit logs
* [ ] Advanced team management

---

## Security Principles

CodeMesh follows basic security principles:

* Password hashing
* JWT authentication
* Protected API routes
* Role-based authorization
* Organization-level isolation
* Environment-based secrets
* No secrets committed to Git
* Input validation
* Backend authorization checks

---

## Vision

CodeMesh aims to make unfamiliar repositories easier to understand.

Instead of a new developer spending hours manually navigating thousands of files, CodeMesh will provide:

```text
Repository
    ↓
Knowledge Base
    ↓
Visual Code Graph
    ↓
File & Function Understanding
    ↓
Security Intelligence
    ↓
AI Repository Assistant
```

The goal is to turn a complex codebase into an understandable, searchable, and actionable engineering knowledge system.

---

## License

This project is currently under development.


[1]: https://github.com/Uhani007/CodeMesh-AI "GitHub - Uhani007/CodeMesh-AI: AI Repository Knowledge & Security Intelligence Platform · GitHub"
