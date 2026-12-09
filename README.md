# Blood Bank Finder

A full-stack healthcare web application enabling seekers to locate nearby blood banks with available stock for a required blood group, view locations on an interactive map, call banks directly, and get directions—while providing secure, bank-scoped stock management for blood bank staff and facility/staff administration for administrators.

> **Current Project Phase:** Phase 08 (Zero-Cost Deployment Preparation Complete — awaiting approval for Phase 09).
> website link-->-  https://3e1cf831.blod-bank-finder.pages.dev

## Documentation

- [Project Context](PROJECT_CONTEXT.md) — Master project requirements, roles, business rules, and governance.
- [Development Plan](DEVELOPMENT_PLAN.md) — Phase 00–10 roadmap and completion status.
- [System Architecture](docs/ARCHITECTURE.md) — System design, location/geocoding strategy, authentication, security controls, and proposed monorepo structure.
- [Frontend Architecture](docs/FRONTEND_ARCHITECTURE.md) — Component structure, routing, design system, mock data layer, and integration points.
- [Database Design](docs/DATABASE_DESIGN.md) — PostgreSQL schema, ER diagram, constraints, indexes, and transactional invariants.
- [API Documentation](docs/API_DOCUMENTATION.md) — Versioned `/api/v1/` REST endpoint contracts, schemas, and frontend compatibility matrix.
- [Data Flow Documentation](docs/DATA_FLOW.md) — Core user and system workflows with Mermaid diagrams.
- [Testing Report](docs/TESTING_REPORT.md) — Phase 07 automated, static, responsive, and live E2E verification results.
- [Security Review](docs/SECURITY_REVIEW.md) — Phase 07 threat assessment, applied hardening fixes, and operational risks.
- [Infrastructure Architecture](docs/INFRASTRUCTURE.md) — Zero-cost Cloudflare Pages + Functions proxy, Render, and Neon PostgreSQL deployment design.
- [Production Setup Guide](docs/PRODUCTION_SETUP.md) — Windows 11 + PowerShell deployment runbook for Neon, Render, and Cloudflare Pages.
- [Backup and Restore Guide](docs/BACKUP_AND_RESTORE.md) — `pg_dump` / `pg_restore` and local viva fallback procedures.

## Local Setup

### Backend (FastAPI + PostgreSQL 17 + Alembic + JWT/RBAC)

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Configure backend/.env from backend/.env.example (DATABASE_URL, JWT secrets)
alembic upgrade head
python -m app.cli.create_admin --username admin_user
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pytest -v
```

### Frontend (React + Vite + TypeScript)

```bash
cd frontend
npm install
# Configure frontend/.env from frontend/.env.example (VITE_API_BASE_URL=http://localhost:8000/api/v1)
npm run dev -- --host localhost --port 5173
npm test
npm run build
```

*Note: Start both the backend (`http://localhost:8000`) and frontend (`http://localhost:5173`) on the `localhost` hostname so same-site `HttpOnly` refresh and CSRF cookies work seamlessly.*
