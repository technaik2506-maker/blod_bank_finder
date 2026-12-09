# DEVELOPMENT_PLAN.md — Blood Bank Finder

This document tracks the strict phase-by-phase execution of the **Blood Bank Finder** project. Work must only proceed on the currently approved phase, and each phase requires explicit user approval before advancing.

---

## Phase Overview & Status

| Phase | Name | Status | Notes |
| :--- | :--- | :--- | :--- |
| **PHASE 00** | Master project instructions and planning | **Approved / Completed** | Workspace inspected; `PROJECT_CONTEXT.md` and `DEVELOPMENT_PLAN.md` created. |
| **PHASE 01** | Architecture, requirements finalization and project structure | **Approved / Completed** | Created `docs/ARCHITECTURE.md`, `docs/DATABASE_DESIGN.md`, `docs/API_DOCUMENTATION.md`, `docs/DATA_FLOW.md`, and `README.md` links; updated context and plan. |
| **PHASE 02** | Frontend development using mock data | **Approved / Completed** | Built full React + Vite + TS + Tailwind + React-Leaflet frontend with mock services, Vitest tests (9/9 passing), production build, and live browser QA. |
| **PHASE 03** | Backend development and API implementation | **Approved / Completed** | Built modular FastAPI `/api/v1/` app, Haversine, Nominatim geocoding adapter, search/stock/admin services, temporary in-memory repo, 27/27 Pytest tests passing, and Swagger/Uvicorn verification. |
| **PHASE 04** | PostgreSQL database implementation and migrations | **Approved / Completed** | Implemented SQLAlchemy 2.x ORM models, Alembic `0001_initial_schema`, `SqlAlchemy*` repositories, atomic transactions + `FOR UPDATE`, verified live against PostgreSQL 17.12 (`blood_bank_finder` migrations + `blood_bank_finder_test` 35/35 Pytest passing). |
| **PHASE 05** | Authentication and role-based authorization | **Approved / Completed** | Implemented Argon2id hashing, JWT access (`15m` Bearer) + refresh (`7d` HttpOnly cookie) with `auth_sessions` rotation/reuse detection, double-submit CSRF, login rate limiting, safe admin bootstrap CLI, and 45/45 Pytest passing against PostgreSQL 17.12. |
| **PHASE 06** | Frontend/backend integration | **Approved / Completed** | Replaced runtime mock data/auth with Axios API services (`VITE_API_BASE_URL`), in-memory access token + single-flight cookie refresh/CSRF (`csrf_token` path `/`), reload session restoration, centralized error handling, `403` guards, 18/18 Vitest + 45/45 Pytest + live E2E persistence verified. |
| **PHASE 07** | Testing, debugging and security verification | **Approved / Completed** | Completed full backend/DB/security/frontend/dependency audits; fixed phone digit validation, username rate-limit key normalization, missing-user Argon2 timing, and URI/ID/password edge guards; verified 49/49 Pytest, 23/23 Vitest, `tsc --noEmit`, `vite build`, 5 responsive viewports, and live E2E; authored `docs/TESTING_REPORT.md` and `docs/SECURITY_REVIEW.md`. |
| **PHASE 08** | Server and infrastructure configuration | **Completed (Pending Approval)** | Prepared ₹0 hosting architecture (`render.yaml`, Cloudflare Pages Functions `/api/v1/*` proxy, `pool_recycle=300` for Neon), prod/test `.env.*.example` templates, GitHub Actions CI (`.github/workflows/ci.yml`), proxy/config tests (26/26 Vitest, 49/49 Pytest, YAML + isolated migration round-trip), and `docs/INFRASTRUCTURE.md`, `PRODUCTION_SETUP.md`, `BACKUP_AND_RESTORE.md`. |
| **PHASE 09** | Production deployment | Not Started | Deploy application, database, and HTTPS configuration; verify live functionality. |
| **PHASE 10** | Documentation, optimization and final viva preparation | Not Started | Finalize all docs (`README.md`, `API_DOCUMENTATION.md`, `DATABASE_DESIGN.md`, `TESTING.md`), performance checks, and viva walkthrough notes. |

---

## Detailed Phase Breakdown

### PHASE 00: Master project instructions and planning
- **Objectives:** Inspect workspace, preserve any existing files, establish `PROJECT_CONTEXT.md` and `DEVELOPMENT_PLAN.md`, and align on scope and governance rules before writing any code.
- **Deliverables:**
  - `PROJECT_CONTEXT.md`
  - `DEVELOPMENT_PLAN.md`
  - Phase 00 Completion Report
- **Status:** Approved and Completed.

### PHASE 01: Architecture, requirements finalization and project structure
- **Deliverables Completed:**
  - `docs/ARCHITECTURE.md` (system, location, auth, security, and monorepo folder structure)
  - `docs/DATABASE_DESIGN.md` (ER diagram, tables, constraints, indexes, and transaction design)
  - `docs/API_DOCUMENTATION.md` (REST contracts under `/api/v1/` and contract refinements)
  - `docs/DATA_FLOW.md` (8 core workflows with Mermaid diagrams)
  - `README.md` (project overview and documentation links)
  - Updated `PROJECT_CONTEXT.md` and `DEVELOPMENT_PLAN.md`
- **Status:** Approved and Completed.

### PHASE 02: Frontend development using mock data
- **Deliverables Completed:**
  - `.gitignore` and `frontend/` React + Vite + TypeScript + Tailwind CSS + React Router + Axios + React-Leaflet + Lucide React application.
  - Public Landing Page (`/`), Search Results Page (`/search`) with interactive Leaflet map & `"MAY BE OUTDATED"` badges, Staff Login (`/staff/login`) & Stock Dashboard (`/staff/dashboard`), Admin Login (`/admin/login`), Admin Dashboard (`/admin/dashboard`), Add/Edit Blood Bank forms (`/admin/blood-banks/new`, `/admin/blood-banks/:id/edit`), and Staff Management (`/admin/staff`).
  - Mock data (`src/mocks/`) and API-ready service contracts (`src/services/contracts.ts`, `src/services/mock/`).
  - `docs/FRONTEND_ARCHITECTURE.md`
  - Verified with Vitest (9/9 tests passing), `tsc -b && vite build`, and live browser inspection across `375px`, `430px`, `768px`, `1366px`, and `1920px` viewports.
- **Status:** Approved and Completed.

### PHASE 03: Backend development and API implementation
- **Deliverables Completed:**
  - Modular `backend/` FastAPI application (`app/api/v1/routes/`, `core/`, `models/`, `schemas/`, `repositories/`, `services/`, `middleware/`, `utils/`).
  - Public `GET /api/v1/health` and `GET /api/v1/blood-banks/search` (GPS + Nominatim geocoding adapter + Haversine distance + server-side 24h staleness & future-timestamp handling).
  - Reusable `StockService` and `AdminService` backed by repository interfaces and an isolated temporary in-memory demonstration store.
  - Protected `/staff/*` and `/admin/*` routes wired behind Phase 05 auth boundary (`401` unauthenticated rejection).
  - 27/27 Pytest unit and integration tests passing; Uvicorn startup & Swagger (`/docs`, `/redoc`, `/openapi.json`) verified.
  - Updated `docs/API_DOCUMENTATION.md` (with frontend compatibility matrix), `PROJECT_CONTEXT.md`, `DEVELOPMENT_PLAN.md`, and `README.md`.
- **Status:** Approved and Completed.

### PHASE 04: PostgreSQL database implementation and migrations
- **Deliverables Completed:**
  - SQLAlchemy 2.x ORM models (`BloodBankModel`, `UserModel`, `BloodStockModel`, `StockUpdateLogModel`) in `backend/app/models/orm.py` with unique/check/FK constraints and indexes.
  - Database config (`DATABASE_URL`, `DATABASE_ECHO`, `DATABASE_POOL_SIZE`, `DATABASE_MAX_OVERFLOW`, `REPOSITORY_BACKEND`), engine/session lifecycle, and `check_database_health` in `backend/app/db/`.
  - Alembic configuration (`alembic.ini`, `alembic/env.py`) and `0001_initial_schema` migration verified with offline PostgreSQL DDL generation (`--sql`) and online `upgrade -> current -> history -> downgrade -> upgrade` round-trips.
  - PostgreSQL-backed `SqlAlchemy*` repositories in `backend/app/repositories/sqlalchemy.py` including atomic stock + audit log transactions with `SELECT ... FOR UPDATE` on PostgreSQL and 8-group initialization on bank creation.
  - Pytest suite: 35 passed, 0 skipped against live PostgreSQL 17.12 (`blood_bank_finder_test` for destructive live PostgreSQL tests; `blood_bank_finder` migrated cleanly via `alembic upgrade head`, `downgrade -1`, `upgrade head`).
- **Status:** Approved and Completed.

### PHASE 05: Authentication and role-based authorization
- **Deliverables Completed:**
  - Argon2id password hashing (`argon2-cffi`) and JWT access/refresh tokens (`PyJWT`) in `backend/app/core/security.py`.
  - Database-backed `auth_sessions` table (`0002_auth_sessions` Alembic migration verified on PostgreSQL `blood_bank_finder`) storing SHA-256 refresh hashes with atomic rotation and family-wide reuse detection.
  - Endpoints `/api/v1/auth/login`, `/refresh`, `/logout`, `/me` with sliding-window login rate limiting (`429`) and double-submit `X-CSRF-Token` protection on cookie endpoints.
  - Protected `/api/v1/staff/*` (`require_staff` deriving `blood_bank_id` strictly from DB user record) and `/api/v1/admin/*` (`require_admin`).
  - Safe admin bootstrap CLI (`python -m app.cli.create_admin --username ...`) with no hardcoded credentials.
  - Complete Pytest suite: **45 passed, 0 failed** against live PostgreSQL 17.12 (`blood_bank_finder_test`).
- **Status:** Completed (awaiting user approval to proceed to Phase 06).

### PHASE 06: Frontend/backend integration
- **Deliverables Completed:**
  - Configured `VITE_API_BASE_URL` and `VITE_USE_MOCK_DATA` in `frontend/.env.example`, isolating mock services strictly to Vitest suites and explicit dev opt-in (`IS_MOCK_MODE`) with zero silent mock fallback.
  - Added in-memory access token store (`src/services/tokenStore.ts`), centralized error extractor (`src/services/apiError.ts`), and Axios client (`src/services/apiClient.ts`) with `withCredentials: true`, `Authorization: Bearer`, `X-CSRF-Token` double-submit attachment, single-flight `/auth/refresh` on `401`, and automatic session-expiration cleanup.
  - Updated `backend/app/api/v1/routes/auth.py` so `csrf_token` uses `path="/"` (allowing SPA JS to read it across routes for refresh/logout) while keeping `refresh_token` `HttpOnly` and scoped to `/api/v1/auth`.
  - Connected `apiSearchService`, `apiAuthService`, `apiStaffService`, and `apiAdminService` to live `/api/v1/*` endpoints, updated `AuthContext` for reload session restoration, and added inline `403 Access Restricted` guards in `ProtectedRoute`.
  - Verified with **18/18 Vitest**, `tsc -b && vite build`, **45/45 Pytest** against PostgreSQL 17.12, and full live browser E2E verification including reload session restoration and persistence across backend restart.
- **Status:** Completed (awaiting user approval to proceed to Phase 07).

### PHASE 07: Testing, debugging and security verification
- **Deliverables Completed:**
  - Full security, API contract, database integrity, dependency, static AST/sink, and responsive UI audit (`375px`, `430px`, `768px`, `1366px`, `1920px`).
  - Fixed 4 codebase bugs/hardening gaps (digit-count phone & stripped-name validation, rate-limit username normalization, missing-user Argon2id timing mitigation, frontend `directions_url` scheme & malformed edit ID/password guards) plus `backend/README.md` sync.
  - Added regression test suites: `backend/tests/integration/test_phase07_security_and_regression.py` and `frontend/src/test/phase07SecurityAndEdgeCases.test.tsx`.
  - Verified **49/49 Pytest** (against `blood_bank_finder_test` PostgreSQL 17.12), **23/23 Vitest**, `tsc --noEmit` (`0` errors), `vite build`, and live browser E2E + responsive viewport verification.
  - Created `docs/TESTING_REPORT.md` and `docs/SECURITY_REVIEW.md`.
- **Status:** Completed (awaiting user approval to proceed to Phase 08).

### PHASE 08: Server and infrastructure configuration
- **Deliverables Completed:**
  - Designed zero-cost deployment architecture: GitHub + GitHub Actions CI, Cloudflare Pages (React `dist/`) + Cloudflare Pages Functions (`/api/v1/*` same-origin proxy preserving `HttpOnly` `refresh_token` and `csrf_token` cookies without third-party cookie reliance), Render Free Web Service (native Python 3.14, `--workers 1 --proxy-headers`), and Neon managed PostgreSQL (`?sslmode=require`, `pool_pre_ping=True`, `pool_recycle=300`).
  - Created `frontend/functions/api/v1/[[path]].ts`, `render.yaml`, `backend/.python-version`, `.github/workflows/ci.yml`, `backend/.env.test.example`, `backend/.env.production.example`, and `frontend/.env.production.example`.
  - Updated `apiClient.ts` production fallback to `/api/v1` and `.gitignore` to permit safe `!.env.*.example` templates while keeping real `.env` files ignored.
  - Verified `.github/workflows/ci.yml` and `render.yaml` with PyYAML, Alembic round-trip + **49/49 Pytest** against `blood_bank_finder_test`, `tsc --noEmit` (including strict check on proxy function), **26/26 Vitest**, and production `vite build` (`VITE_API_BASE_URL=/api/v1`).
  - Documented `docs/INFRASTRUCTURE.md`, `docs/PRODUCTION_SETUP.md`, and `docs/BACKUP_AND_RESTORE.md`.
- **Status:** Completed (awaiting user approval to proceed to Phase 09).

### PHASE 09: Production deployment
- **Planned Work:**
  - Deploy frontend, backend, and PostgreSQL database; verify live environment and smoke-test all roles.

### PHASE 10: Documentation, optimization and final viva preparation
- **Planned Work:**
  - Audit and finalize all 6 documentation files (`PROJECT_CONTEXT.md`, `DEVELOPMENT_PLAN.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `TESTING.md`, `README.md`).
  - Perform final code/UX polish and prepare clear architectural explanations for viva review.

---

## Pending Work
- Awaiting user approval of Phase 08 to begin **Phase 09: Production deployment**.

## Known Issues
- Free hosting tiers sleep on inactivity (Render ~15m, Neon ~5m) and impose usage caps (Nominatim 1 req/s, Pages Functions 100k req/day); process-local login rate limiter resets on Render cold restarts (acceptable for single-worker free demo, Redis deferred for multi-worker scaling).
- `npm audit` reports 6 dev-only advisories in `vitest`/`esbuild`/`tinypool` (requiring a breaking `vitest@5.x` upgrade); production runtime dependencies report 0 vulnerabilities.
- Vite production bundle (`dist/assets/index-*.js` at ~505 kB) triggers Rollup's default 500 kB chunk-size informational warning; code-splitting optimization is planned for Phase 10.
