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
