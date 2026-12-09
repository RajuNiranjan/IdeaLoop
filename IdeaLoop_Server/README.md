# IdeaLoop AI – Backend (`IdeaLoop_Server`)

InnovateX 2026 **IdeaLoop AI** is a modular monolithic FastAPI + PostgreSQL (with `pgvector`) backend for an AI-powered Employee Innovation Management Platform.

---

## 1. Key Capabilities

- **OAuth 2.0 / OIDC Authentication Only**: Google and Microsoft SSO with server-side `state` and `nonce` verification, JWKS cryptographic ID token signature verification, and explicit authenticated account linking (no email/password login, no automatic email-based account merging).
- **Custom JWT & Rotating Refresh Tokens**: Short-lived JWT access tokens (`15 min` default) and opaque SHA-256 hashed refresh tokens (`7 days` default) with PostgreSQL row-level locking, automatic reuse detection, and family revocation.
- **Centralized RBAC**: Strict `USER`, `ADMIN`, and `SUPERADMIN` roles with centralized permission constants, object-level ownership checks, and privilege escalation prevention.
- **Idea Lifecycle Management**: Transaction-safe `IDEA-001` code generation, pagination, search, filtering, sorting, soft deletion, and workflow state transitions.
- **AI-Powered Idea Evaluation**: Structured multi-provider AI evaluation across Feasibility, Business Impact, Cost & Effort, and Strategic Alignment with backend-computed weighted scoring (`0–100`), rationale, strengths, weaknesses, risks, missing info, and evaluation history.
- **Semantic Duplicate & Overlap Detection**: Pre-submission and post-submission vector embeddings stored in PostgreSQL `pgvector` with HNSW cosine similarity search, candidate reranking, configurable similarity thresholds, LLM overlap explanations, relationship linking, and non-destructive merge workflows.
- **AI Improvement Suggestions**: Actionable MVP recommendations, scope reduction ideas, technical improvements, risks, edge cases, missing requirements, and success metrics stored with history.
- **Reviews, Comments & Decision Workflow**: Validated state machine (`SUBMITTED` -> `UNDER_REVIEW` -> `NEEDS_REVISION` / `APPROVED` / `PARKED` / `REJECTED` -> `IN_IMPLEMENTATION` -> `COMPLETED`) with mandatory audit trail and status history.
- **Implementation & Business Impact Tracking**: Approved ideas enter implementation projects with milestone progress calculation and separated baseline/planned vs realised impact metrics.
- **Dashboard Analytics, Notifications & Immutable Audit Logs**: SQL-aggregated dashboards, in-app notifications, and structured JSON logging with request IDs.

---

## 2. Technology Stack

- **Python 3.12+** & **FastAPI**
- **PostgreSQL 16** with **pgvector**
- **SQLAlchemy 2.0 (async)** + **asyncpg** + **Alembic**
- **Pydantic v2** & **Pydantic Settings**
- **OpenAI Python SDK**
- **PyJWT** & **Argon2** & **HTTPX**
- **Docker** & **Docker Compose**
- **Pytest** & **pytest-asyncio**

---

## 3. Project Structure

```text
IdeaLoop_Server/
├── app/
│   ├── main.py
│   ├── core/            # config, security, exceptions, logging, permissions, dependencies
│   ├── database/        # declarative base, async session, alembic migrations
│   ├── models/          # SQLAlchemy 2.0 models (18 tables)
│   ├── schemas/         # Pydantic v2 request/response schemas
│   ├── repositories/    # Async database access layer
│   ├── services/        # Business logic & transaction orchestration
│   ├── ai/              # OpenAI client, versioned prompts, evaluation/improvement/duplicate engines
│   ├── api/v1/          # Versioned REST endpoints
│   └── utils/           # enums, pagination, datetime, validators
├── scripts/
│   ├── seed_data.py
│   └── create_superadmin.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── api/
├── .env.example
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## 4. Prerequisites

- Docker & Docker Compose
- Python 3.12+ (for running scripts/tests locally outside Docker)

---

## 5. Environment Setup

Copy `.env.example` to `.env` and configure values as needed:

```bash
cp .env.example .env
```

> **Note**: The backend starts cleanly in development without requiring Google, Microsoft, or OpenAI credentials upfront. OAuth and AI endpoints return clear `503 Service Unavailable` messages until their credentials are configured.

---

## 6. Docker Setup & Running Locally

Start PostgreSQL (`pgvector/pgvector:pg16`) and the FastAPI server (with automatic reload and Alembic migrations):

```powershell
.\run_dev.ps1          # or .\run_dev.bat (runs docker compose up --build)
```

Or run Docker Compose directly:

```bash
docker compose up --build
```

Services:
- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
- Health check: `GET http://localhost:8000/health`
- Readiness check: `GET http://localhost:8000/health/ready`

---

## 7. Database Migrations (Alembic)

Apply all migrations:

```bash
docker compose exec api alembic upgrade head
```

Generate a new migration after model changes:

```bash
docker compose exec api alembic revision --autogenerate -m "describe_change"
```

---

## 8. Seed Data & SUPERADMIN Bootstrap

Seed the 8 InnovateX 2026 sample ideas (`IDEA-001` through `IDEA-008`):

```bash
docker compose exec api python -m scripts.seed_data
```

Explicitly create or promote an initial `SUPERADMIN` account (never assigned automatically on OAuth login):

```bash
docker compose exec api python -m scripts.create_superadmin --email admin@yourorg.com --name "Platform SuperAdmin"
```

Or configure `BOOTSTRAP_SUPERADMIN_EMAIL` and `BOOTSTRAP_SUPERADMIN_NAME` in `.env` and run:

```bash
docker compose exec api python -m scripts.create_superadmin
```

---

## 9. Authentication Flow (Google & Microsoft OAuth)

1. Client calls `GET /api/v1/auth/google/login` or `GET /api/v1/auth/microsoft/login`.
2. Backend generates cryptographically random `state` and `nonce`, stores hashed `state` in PostgreSQL (`oauth_states`, 10-min TTL), and redirects to the provider.
3. Provider redirects to `/api/v1/auth/{provider}/callback?code=...&state=...`.
4. Backend atomically consumes `state`, exchanges the authorization code, fetches provider JWKS keys, and cryptographically verifies signature, `iss`, `aud`, `exp`, `nonce`, and `email_verified`/`tid`.
5. Backend issues a short-lived JWT access token (`Bearer`) and a rotating opaque refresh token (returned and stored in an `HttpOnly`, `SameSite` cookie).
6. Use `POST /api/v1/auth/refresh` to rotate refresh tokens, `POST /api/v1/auth/logout` to revoke the current session family, and `POST /api/v1/auth/logout-all` to revoke all sessions.

### Configuring OAuth Later

- **Google Cloud Console**: Create OAuth 2.0 Web Client, add `GOOGLE_REDIRECT_URI` (default `http://localhost:8000/api/v1/auth/google/callback`), and set `GOOGLE_CLIENT_ID` & `GOOGLE_CLIENT_SECRET`.
- **Microsoft Entra ID**: Register an App in Azure Portal, add `MICROSOFT_REDIRECT_URI` (default `http://localhost:8000/api/v1/auth/microsoft/callback`), and set `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`, & `MICROSOFT_TENANT_ID`.

### Configuring AI Providers Later

IdeaLoop supports multi-provider AI orchestration (`app/ai/orchestrator.py`). Configure at least one provider in `.env`:

- **OpenAI**: `OPENAI_API_KEY`, `OPENAI_MODEL` (default `gpt-4o-mini`), `OPENAI_EMBEDDING_MODEL` (default `text-embedding-3-small`)
- **NVIDIA NIM**: `NVIDIA_ULTRA_API_KEY` (`nvidia/nemotron-3-ultra-550b-a55b`), `NVIDIA_LIGHTNING_API_KEY` (`nvidia/nemotron-3.5-lightning-30b-a3b`), `NVIDIA_EMBED_API_KEY` (`nvidia/nemotron-3.5-embed-1b`), `NVIDIA_RERANK_API_KEY` (`nvidia/nemotron-3.5-rerank-8b`)
- **Google Gemini**: `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-2.5-flash`), `GEMINI_EMBEDDING_MODEL` (default `gemini-embedding-001`)
- **Anthropic Claude**: `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` (default `claude-3-5-sonnet-latest`)
- **xAI Grok**: `XAI_API_KEY`, `XAI_MODEL` (default `grok-2-latest`)

---

## 10. API Overview (`/api/v1`)

| Domain | Endpoints |
| :--- | :--- |
| **Auth** | `GET /auth/google/login`, `GET /auth/google/callback`, `GET /auth/google/link`, `GET /auth/microsoft/login`, `GET /auth/microsoft/callback`, `GET /auth/microsoft/link`, `POST /auth/refresh`, `POST /auth/logout`, `POST /auth/logout-all`, `GET /auth/me` |
| **Users** | `GET /users/me`, `PUT /users/me`, `GET /users`, `GET /users/{id}`, `PATCH /users/{id}/status`, `PATCH /users/{id}/role`, `GET /users/{id}/activity` |
| **Ideas** | `POST /ideas`, `GET /ideas`, `GET /ideas/{id}`, `PUT /ideas/{id}`, `DELETE /ideas/{id}`, `POST /ideas/{id}/assign-reviewer` |
| **AI Evaluation** | `POST /ideas/{id}/evaluate`, `GET /ideas/{id}/evaluation`, `GET /ideas/{id}/evaluations`, `GET /evaluations` |
| **Duplicates** | `POST /ideas/check-duplicates`, `GET /ideas/{id}/duplicates`, `POST /ideas/{id}/relationships`, `DELETE /ideas/{id}/relationships/{rel_id}`, `POST /ideas/{id}/merge` |
| **Suggestions** | `POST /ideas/{id}/suggestions/generate`, `GET /ideas/{id}/suggestions` |
| **Comments & Reviews** | `POST/GET /ideas/{id}/comments`, `PUT/DELETE /comments/{id}`, `POST/GET /ideas/{id}/reviews` |
| **Workflow** | `POST /ideas/{id}/decision`, `GET /ideas/{id}/history` |
| **Implementation & Impact** | `POST/GET /implementations`, `GET/PUT /implementations/{id}`, `POST /implementations/{id}/milestones`, `PUT /milestones/{id}`, `POST/GET /implementations/{id}/impact`, `PUT /impact/{id}` |
| **Dashboard** | `GET /dashboard/overview`, `GET /dashboard/department-stats`, `GET /dashboard/idea-status-stats`, `GET /dashboard/impact` |
| **Notifications** | `GET /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/read-all` |
| **Admin** | `GET /admin/audit-logs`, `GET /admin/configs`, `PUT /admin/configs/{key}`, `PUT /admin/ai-config` |

---

## 11. Running Tests

Run the full Pytest suite (no external Google, Microsoft, or OpenAI credentials required):

```bash
pytest -v
```

Inside Docker:

```bash
docker compose exec api pytest -v
```

---

## 12. Troubleshooting

- **`503 Service Unavailable` on `/auth/...` or AI endpoints**: Ensure `GOOGLE_CLIENT_*`, `MICROSOFT_CLIENT_*`, or `OPENAI_API_KEY` are populated in `.env`.
- **Database connection refused**: Ensure PostgreSQL container is healthy (`docker compose ps`) and run `alembic upgrade head`.
- **Production startup error on `JWT_SECRET_KEY` or `CORS_ORIGINS`**: When `APP_ENV=production`, `DEBUG` must be `false`, `CORS_ORIGINS` cannot contain `*`, and `JWT_SECRET_KEY` must be at least 32 characters and not a default placeholder.
