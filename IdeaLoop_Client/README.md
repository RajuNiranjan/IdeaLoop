# IdeaLoop AI – Frontend (`IdeaLoop_Client`)

InnovateX 2026 **IdeaLoop AI** is a responsive Next.js (App Router) + TypeScript enterprise SaaS frontend integrated with the FastAPI + PostgreSQL backend.

---

## 1. Technology Stack

- **Next.js 15** (App Router) & **React 19**
- **TypeScript** (strict mode)
- **Tailwind CSS v4** & **Radix UI / shadcn-style UI primitives**
- **TanStack Query** (server state, caching, query invalidation)
- **Redux Toolkit** (non-sensitive UI & auth initialization state only)
- **React Hook Form** + **Zod** (reusable form validation schemas)
- **Axios** (centralized HTTP client, interceptors, coordinated token refresh)
- **Recharts** (dashboard KPIs, radar evaluation charts, impact bar charts)
- **Sonner** (toast notifications) & **date-fns** & **Lucide React**
- **Vitest** + **React Testing Library**

---

## 2. Environment Setup

Copy `.env.example` to `.env.local`:

```bash
cp .env.example .env.local
```

Variables:

```env
NEXT_PUBLIC_APP_NAME=IdeaLoop AI
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_ENABLE_GOOGLE_LOGIN=true
NEXT_PUBLIC_ENABLE_MICROSOFT_LOGIN=true
```

No OAuth client secrets or JWT secrets are stored in the frontend.

---

## 3. Running Locally

```bash
npm install
npm run dev
```

Open `http://localhost:3000`.

---

## 4. Scripts & Quality Checks

```bash
npm run typecheck   # Strict TypeScript check (tsc --noEmit)
npm run lint        # ESLint check
npm run test        # Vitest + React Testing Library suite
npm run build       # Production Next.js build
```

---

## 5. Authentication & Session Architecture

1. Users sign in exclusively via **Google** (`/auth/google/login`) or **Microsoft** (`/auth/microsoft/login`) OAuth 2.0 / OIDC.
2. The FastAPI backend completes OAuth verification, sets a secure `HttpOnly` refresh token cookie, and redirects to `/auth/callback`.
3. `/auth/callback` triggers `POST /api/v1/auth/refresh` (with `withCredentials: true`), storing the short-lived access token **in memory only** (never in `localStorage` or Redux).
4. Axios response interceptors coordinate concurrent `401` responses into a single refresh attempt with no infinite loops.
5. `ProtectedRoute`, `RoleGuard`, and `PermissionGuard` enforce UI access based on `USER`, `ADMIN`, and `SUPERADMIN` permissions while the backend remains authoritative.
