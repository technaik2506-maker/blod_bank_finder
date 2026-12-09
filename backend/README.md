# Blood Bank Finder — Backend API (Phase 03)

Modular FastAPI REST API providing geographical blood bank search, Haversine distance calculation, geocoding provider abstraction, and reusable stock/admin business services backed by an isolated in-memory demonstration repository.

> **Phase 03 Scope:** PostgreSQL + Alembic persistence (Phase 04) and JWT/Argon2id authentication + RBAC (Phase 05) are not yet enabled. Protected `/staff/*` and `/admin/*` routes reject unauthenticated requests until Phase 05.

## Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## Run Server

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health Check: `http://127.0.0.1:8000/api/v1/health`

## Run Tests

```powershell
pytest
```
