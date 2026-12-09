# DEVELOPMENT_PLAN.md — Blood Bank Finder

This document tracks the strict phase-by-phase execution of the **Blood Bank Finder** project. Work must only proceed on the currently approved phase, and each phase requires explicit user approval before advancing.

---

## Phase Overview & Status

| Phase | Name | Status | Notes |
| :--- | :--- | :--- | :--- |
| **PHASE 00** | Master project instructions and planning | **Approved / Completed** | Workspace inspected; `PROJECT_CONTEXT.md` and `DEVELOPMENT_PLAN.md` created. |
| **PHASE 01** | Architecture, requirements finalization and project structure | **Approved / Completed** | Created `docs/ARCHITECTURE.md`, `docs/DATABASE_DESIGN.md`, `docs/API_DOCUMENTATION.md`, `docs/DATA_FLOW.md`, and `README.md` links; updated context and plan. |
| **PHASE 02** | Frontend development using mock data | **Approved / Completed** | Built full React + Vite + TS + Tailwind + React-Leaflet frontend with mock services, Vitest tests (9/9 passing), production build, and live browser QA. |
| **PHASE 03** | Backend development and API implementation | **Completed (Pending Approval)** | Built modular FastAPI `/api/v1/` app, Haversine, Nominatim geocoding adapter, search/stock/admin services, temporary in-memory repo, 27/27 Pytest tests passing, and Swagger/Uvicorn verification. |
| **PHASE 04** | PostgreSQL database implementation and migrations | Not Started | Configure SQLAlchemy models, PostgreSQL connection, Alembic migrations, constraints, and seed/init scripts. |
| **PHASE 05** | Authentication and role-based authorization | Not Started | Implement Argon2 password hashing, JWT auth, RBAC dependencies, server-side staff bank scoping, and auth rate limiting. |
| **PHASE 06** | Frontend/backend integration | Not Started | Replace frontend mock services with real Axios API calls, auth token lifecycle, and end-to-end error/loading handling. |
| **PHASE 07** | Testing, debugging and security verification | Not Started | Execute Pytest, Vitest, Playwright E2E, Postman API verification, and security/authorization audits; document in `TESTING.md`. |
| **PHASE 08** | Server and infrastructure configuration | Not Started | Prepare production build configs, environment templates, reverse proxy/WSGI/ASGI setup, and health checks. |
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
- **Status:** Completed (awaiting user approval to proceed to Phase 04).

### PHASE 04: PostgreSQL database implementation and migrations
- **Planned Work:**
  - Implement SQLAlchemy models for `users`, `blood_banks`, `blood_stock`, and `stock_update_logs`.
  - Configure PostgreSQL and Alembic migrations with all required constraints (unique username, unique bank+blood_group, non-negative units, valid coordinates, FKs).
  - Ensure transactional stock updates and bank-level `stock_last_updated_at` updates.
  - Synchronize `DATABASE_DESIGN.md`.

### PHASE 05: Authentication and role-based authorization
- **Planned Work:**
  - Implement Argon2 password hashing and JWT token issuance/validation.
  - Enforce RBAC dependencies (`staff`, `admin`) and server-side derivation of `blood_bank_id` for staff actions.
  - Add login rate limiting and verify unauthorized/cross-bank access is rejected.

### PHASE 06: Frontend/backend integration
- **Planned Work:**
  - Connect React frontend to FastAPI backend via Axios service layer.
  - Implement persistent auth state, protected routes, real geocoding & search flow, transactional stock updates, and admin CRUD.
  - Handle network, validation, auth expiry, and geolocation edge cases cleanly.

### PHASE 07: Testing, debugging and security verification
- **Planned Work:**
  - Run backend Pytest suite (unit + integration + RBAC/IDOR security tests).
  - Run frontend Vitest suite.
  - Run Playwright E2E tests for critical workflows (Seeker search, Staff update, Admin management).
  - Verify API collection with Postman.
  - Record all results in `TESTING.md`.

### PHASE 08: Server and infrastructure configuration
- **Planned Work:**
  - Configure production environment variables, CORS, build scripts, database startup/migration flow, and server process configuration.

### PHASE 09: Production deployment
- **Planned Work:**
  - Deploy frontend, backend, and PostgreSQL database; verify live environment and smoke-test all roles.

### PHASE 10: Documentation, optimization and final viva preparation
- **Planned Work:**
  - Audit and finalize all 6 documentation files (`PROJECT_CONTEXT.md`, `DEVELOPMENT_PLAN.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `TESTING.md`, `README.md`).
  - Perform final code/UX polish and prepare clear architectural explanations for viva review.

---

## Pending Work
- Awaiting user approval of Phase 03 to begin **Phase 04: PostgreSQL database implementation and migrations**.

## Known Issues
- Phase 03 uses a temporary non-persistent in-memory repository (`InMemoryDataStore`) until PostgreSQL + Alembic migrations are implemented in Phase 04.
- Protected `/staff/*` and `/admin/*` endpoints reject unauthenticated requests (`401`) until JWT + Argon2id authentication and RBAC are implemented in Phase 05.
- Minor field-name differences exist between Phase 02 frontend TypeScript interfaces and Phase 03 backend search response schemas (documented in `docs/API_DOCUMENTATION.md` Section 7 for Phase 06 integration).
