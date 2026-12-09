# Blood Bank Finder — Backend API

Modular FastAPI REST API with PostgreSQL persistence via SQLAlchemy 2.x, `psycopg` v3, Alembic migrations, Argon2id password hashing, JWT + `HttpOnly` refresh session rotation, and role-based access control.

> **Current Status:** Phases 03–07 Complete — PostgreSQL persistence, Argon2id/JWT/CSRF authentication, RBAC (`seeker`/`staff`/`admin`), login rate limiting, and full security/regression testing active.

## 1. Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## 2. Database Configuration (`.env`)

Configure your PostgreSQL connection in `backend/.env` (never commit `.env`):

```env
REPOSITORY_BACKEND=postgresql
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/blood_bank_finder
DATABASE_ECHO=false
DATABASE_POOL_SIZE=5
DATABASE_MAX_OVERFLOW=10
```

Create the PostgreSQL database (`blood_bank_finder`) and an isolated test database (`blood_bank_finder_test`) if running live PostgreSQL tests:

```sql
CREATE DATABASE blood_bank_finder;
CREATE DATABASE blood_bank_finder_test;
```

## 3. Alembic Migrations

Run migrations using the configured `DATABASE_URL`:

```powershell
cd backend
alembic upgrade head
alembic current
alembic history
```

## 4. Create Initial Administrator Account (Bootstrap CLI)

No default admin username or password is ever seeded. Create the first admin safely via CLI:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.cli.create_admin --username admin_user
```

The CLI prompts securely for the password (`getpass`), enforces >= 8 characters, hashes it with Argon2id, and prevents duplicate bootstrap accounts unless `--allow-additional` is explicitly provided.

Rollback one revision and re-apply:

```powershell
alembic downgrade -1
alembic upgrade head
```

Generate PostgreSQL DDL offline without connecting to a server:

```powershell
alembic upgrade head --sql
```

## 4. Run Server

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health Check: `http://127.0.0.1:8000/api/v1/health` (returns `200` when DB is reachable or `503` when unreachable)

## 5. Run Tests

Standard unit, API, and SQLAlchemy/Alembic integration suite:

```powershell
cd backend
pytest -v -rs
```

To also run the live PostgreSQL integration test (`tests/integration/test_postgres_live.py`):

```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/blood_bank_finder_test"
pytest -v -rs
```

## 6. Troubleshooting

- **`503 degraded` on `/api/v1/health`:** Verify PostgreSQL is running on port `5432`, credentials in `.env` are valid, and the target database exists. The backend intentionally does **not** fall back silently to in-memory storage when `REPOSITORY_BACKEND=postgresql`.
- **Invalid `DATABASE_URL` error on startup:** Ensure `DATABASE_URL` includes a valid SQLAlchemy driver (`postgresql+psycopg://...`).
- **Alembic `Target database is not up to date`:** Run `alembic current` and `alembic upgrade head`.
