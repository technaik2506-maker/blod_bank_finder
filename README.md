# Blood Bank Finder

A full-stack healthcare web application enabling seekers to locate nearby blood banks with available stock for a required blood group, view locations on an interactive map, call banks directly, and get directions—while providing secure, bank-scoped stock management for blood bank staff and facility/staff administration for administrators.

> **Current Project Phase:** Phase 03 (Backend API & Services Complete — awaiting approval for Phase 04).

## Documentation

- [Project Context](PROJECT_CONTEXT.md) — Master project requirements, roles, business rules, and governance.
- [Development Plan](DEVELOPMENT_PLAN.md) — Phase 00–10 roadmap and completion status.
- [System Architecture](docs/ARCHITECTURE.md) — System design, location/geocoding strategy, authentication, security controls, and proposed monorepo structure.
- [Frontend Architecture](docs/FRONTEND_ARCHITECTURE.md) — Component structure, routing, design system, mock data layer, and integration points.
- [Database Design](docs/DATABASE_DESIGN.md) — PostgreSQL schema, ER diagram, constraints, indexes, and transactional invariants.
- [API Documentation](docs/API_DOCUMENTATION.md) — Versioned `/api/v1/` REST endpoint contracts, schemas, and frontend compatibility matrix.
- [Data Flow Documentation](docs/DATA_FLOW.md) — Core user and system workflows with Mermaid diagrams.

## Local Setup

### Frontend (Phase 02 — Mock Mode)

```bash
cd frontend
npm install
npm run dev
npm test
npm run build
```

### Backend (Phase 03 — In-Memory Mode)

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
pytest
```

*PostgreSQL + Alembic migrations (Phase 04) and JWT authentication (Phase 05) will be added next.*
