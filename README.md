# IdeaLoop AI — Enterprise Employee Innovation Management Platform

**InnovateX 2026 Challenge Submission** — An end-to-end, AI-powered platform that takes employee ideas from raw submission through evaluation, duplicate detection, refinement, structured committee review, implementation tracking, and measurable business impact.

---

## Repository Structure

```text
IdeaLoop/
├── IdeaLoop_Client/          # Next.js 15 + TypeScript SaaS Frontend
├── IdeaLoop_Server/          # FastAPI + PostgreSQL (pgvector) Backend & AI Engine
├── idealoop_deliverables.md  # Flow diagrams, wireframes, ERD & docs
├── demo_script.md            # Presenter walkthrough script (Login -> Implementation & Impact)
├── TEST_IDEAS.md             # Sample test ideas for verification & demoing
└── README.md                 # Root repository documentation (this file)
```

> **Deliverables & Demo Docs:**
> - [idealoop_deliverables.md](./idealoop_deliverables.md) — End-to-end flow diagram, UI wireframes, tech stack & AI model documentation, and full database schema + ER diagram.
> - [demo_script.md](./demo_script.md) — Step-by-step 9-part presenter demo script.
> - [TEST_IDEAS.md](./TEST_IDEAS.md) — Sample ideas dataset for testing and live demos.

---

## Core Capabilities (All 5 Phases)

1. **AI-Powered Idea Evaluation & Scoring**
   - Scores ideas across **Feasibility**, **Business Impact**, **Cost / Effort**, and **Strategic Alignment** (0–10) with concise AI-generated rationales, strengths, weaknesses, risks, and missing information.
   - Computes the overall 0–100 score deterministically in backend Python (`25% Feasibility + 35% Business Impact + 20% Cost/Effort + 20% Strategic Alignment`).
2. **Duplicate & Overlap Detection**
   - Pre-submission (`POST /api/v1/ideas/check-duplicates`) and post-submission (`GET /api/v1/ideas/{id}/duplicates`) semantic similarity search via PostgreSQL `pgvector`.
   - Explains *why* ideas overlap and supports linking (`RELATED`, `OVERLAPPING`) or non-destructive merging (`MERGED_INTO`).
3. **AI-Generated Improvement Suggestions**
   - Generates MVP recommendations, scope reduction ideas, technical improvements, potential risks, edge cases, missing requirements, measurable success metrics, and a phased implementation approach without overwriting the original submission.
4. **Review Workflow, Comments & Decisions**
   - Discussion comments, formal reviewer recommendations (`APPROVE`, `REQUEST_REVISION`, `PARK`, `REJECT`, `COMMENT`), and enforced status transitions (`SUBMITTED` → `UNDER_REVIEW` → `APPROVED` / `NEEDS_REVISION` / `PARKED` / `REJECTED` → `IN_IMPLEMENTATION` → `COMPLETED`) with full decision history and audit logs.
5. **Implementation Tracking & Impact Dashboard**
   - Converts approved ideas into implementation projects with assigned owners, sequenced milestones (with automatic progress % calculation), and **Baseline vs. Planned vs. Realised** business impact metrics visualized on an interactive dashboard.

---

## Individual Projects & Tech Stack

### 1. Frontend — `IdeaLoop_Client`
Located in [`IdeaLoop_Client/`](./IdeaLoop_Client/README.md).

- **Framework:** Next.js 15 (`^15.2.4`, App Router) & React 19 (`^19.0.0`)
- **Language:** TypeScript (`^5.8.2`, strict mode)
- **Styling & UI:** Tailwind CSS v4 (`^4.0.0`), Radix UI primitives, Lucide React icons
- **State & Data:** TanStack React Query (`^5.67.1`), Redux Toolkit (`^2.6.1`), Axios (`^1.8.4`)
- **Forms & Validation:** React Hook Form (`^7.54.2`) + Zod (`^3.24.2`)
- **Charts & UX:** Recharts (`^2.15.1`) for Radar, Pie, Bar, and Area charts; Sonner (`^2.0.1`) for toasts
- **Testing & Linting:** Vitest (`^3.0.9`), React Testing Library, ESLint (`^9.22.0`)

### 2. Backend — `IdeaLoop_Server`
Located in [`IdeaLoop_Server/`](./IdeaLoop_Server/README.md).

- **Framework:** FastAPI (`>=0.115.0`) + Uvicorn (`>=0.32.0`) on Python 3.12+
- **Database & Vector Search:** PostgreSQL 16 + `pgvector` (`>=0.3.5`)
- **ORM & Migrations:** SQLAlchemy 2.0 Async (`>=2.0.35`), `asyncpg` (`>=0.30.0`), Alembic (`>=1.13.3`)
- **Validation & Config:** Pydantic v2 (`>=2.9.0`) & Pydantic Settings (`>=2.6.0`)
- **Auth & Security:** Google & Microsoft OAuth 2.0 / OIDC, PyJWT (`HS256` access tokens + rotating SHA-256 refresh tokens), Argon2, centralized RBAC (`USER`, `ADMIN`, `SUPERADMIN`)
- **AI Orchestration:** OpenAI Python SDK (`>=1.55.0`) + HTTPX (`>=0.27.2`) with strict Pydantic v2 structured JSON validation
- **Testing & Infra:** Pytest, `pytest-asyncio`, `aiosqlite`, Docker & Docker Compose

---

## AI Models & Multi-Provider Architecture

IdeaLoop uses a centralized multi-provider registry (`IdeaLoop_Server/app/ai/orchestrator.py`) that routes tasks by complexity and latency, with automatic provider fallback:

| Task / Role | Configured Models | Why Chosen | Supported Alternatives |
| :--- | :--- | :--- | :--- |
| **Deep Evaluation & Risk Scoring** | `nvidia/nemotron-3-ultra-550b-a55b` / `gpt-4o-mini` | Strong structured reasoning and reliable JSON schema adherence | `claude-3-5-sonnet-latest`, `gemini-2.5-flash`, `grok-2-latest` |
| **Overlap Explanations & Suggestions** | `nvidia/nemotron-3.5-lightning-30b-a3b` / `gpt-4o-mini` | Low latency and cost efficiency for helper & refinement tasks | `gemini-2.5-flash`, any OpenAI-compatible vLLM/Ollama endpoint |
| **Semantic Embeddings** | `nvidia/nemotron-3.5-embed-1b` / `text-embedding-3-small` | High-quality dense vectors for `pgvector` cosine similarity | `gemini-embedding-001` |
| **Candidate Reranking** | `nvidia/nemotron-3.5-rerank-8b` | Two-stage precision reranking on top vector matches | Cosine similarity fallback |

---

## Quick Start (Local Development)

### 1. Start the Backend (`IdeaLoop_Server`)
```bash
cd IdeaLoop_Server
cp .env.example .env
# Configure DATABASE_URL, JWT_SECRET_KEY, OAuth credentials, and at least one AI provider key

pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_data          # Optional: seeds sample data
uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/docs`.

### 2. Start the Frontend (`IdeaLoop_Client`)
```bash
cd IdeaLoop_Client
cp .env.example .env.local
# Ensure NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1

npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Run Quality Checks & Tests
```bash
# Backend
cd IdeaLoop_Server
pytest

# Frontend
cd IdeaLoop_Client
npm run typecheck
npm run lint
npm run test
```

---

## Demo Walkthrough

For a complete live presentation or recording:
1. Follow [`demo_script.md`](./demo_script.md) for the 9-step walkthrough (**Login → Dashboard → Idea CRUD & Pre-Submit Duplicate Check → AI Evaluation → Improvement Suggestions → AI Models → Duplicates & Merge → Reviews & Workflow → Implementation & Impact**).
2. Use the InnovateX sample ideas (`IDEA-001` through `IDEA-008`) or [`TEST_IDEAS.md`](./TEST_IDEAS.md) to demonstrate semantic overlap detection (`IDEA-001` / `IDEA-002` / `IDEA-003`) and AI refinement on vague vs. high-impact proposals (`IDEA-008` vs. `IDEA-001`).
