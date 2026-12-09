# Production Setup Guide (Windows 11 + VS Code + PowerShell) — Phase 08/09 Runbook

This guide prepares the **₹0 hosting setup** using **GitHub**, **Neon PostgreSQL**, **Render**, and **Cloudflare Pages** (with its same-origin `/api/v1/*` Pages Function proxy).

> **Important:** Complete these deployment steps only during **Phase 09 (Production Deployment)** after approval. Do not commit real `.env` secrets to Git.

---

## 1. Environment Templates Reference

| Template File | Purpose | Notes |
| :--- | :--- | :--- |
| `backend/.env.example` | Local Windows development | Points to `localhost:5432/blood_bank_finder` |
| `backend/.env.test.example` | Isolated automated tests | Points to `localhost:5432/blood_bank_finder_test` (DB name must contain `test`) |
| `backend/.env.production.example` | Render + Neon production | `APP_ENV=production`, `COOKIE_SECURE=true`, `?sslmode=require` |
| `frontend/.env.example` | Local Vite dev | `VITE_API_BASE_URL=http://localhost:8000/api/v1` |
| `frontend/.env.production.example` | Cloudflare Pages production | `VITE_API_BASE_URL=/api/v1`, `VITE_USE_MOCK_DATA=false`, plus Pages Function `BACKEND_ORIGIN` |

---

## 2. Generate Distinct Production JWT Secrets (PowerShell)

Run this twice in Windows PowerShell to generate **two different** cryptographically random secrets (never reuse dev secrets or `CHANGE_ME*` strings):

```powershell
cd e:\blod_bank_finder\backend
.\.venv\Scripts\python.exe -c "import secrets; print('JWT_ACCESS_SECRET=' + secrets.token_urlsafe(48)); print('JWT_REFRESH_SECRET=' + secrets.token_urlsafe(48))"
```

Keep these two outputs strictly in your Render environment settings (never inside repository files).

---

## 3. Set Up Neon Managed PostgreSQL (Free Tier)

1. Sign in to Neon (`https://neon.tech`) and create a free-tier project (e.g., `blood-bank-finder`, PostgreSQL 17, nearest region such as AWS Singapore / Mumbai if available).
2. Copy the PostgreSQL connection string from the Neon dashboard (it looks like `postgresql://user:pass@ep-xxxx.aws.neon.tech/neondb?sslmode=require`).
3. Convert the driver prefix for SQLAlchemy + `psycopg` v3:
   ```text
   postgresql+psycopg://USER:PASSWORD@HOST.aws.neon.tech/neondb?sslmode=require
   ```
4. **Run Initial Alembic Migrations from Windows PowerShell** (targeting Neon directly without modifying your local `backend/.env`):
   ```powershell
   cd e:\blod_bank_finder\backend
   $env:DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST.aws.neon.tech/neondb?sslmode=require"
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m alembic current
   Remove-Item Env:DATABASE_URL
   ```
5. **Bootstrap Your First Production Admin Account Safely:**
   ```powershell
   cd e:\blod_bank_finder\backend
   $env:DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST.aws.neon.tech/neondb?sslmode=require"
   .\.venv\Scripts\python.exe -m app.cli.create_admin --username admin_primary
   Remove-Item Env:DATABASE_URL
   ```
   *(You will be prompted securely for a strong >= 8 character password; no password is echoed or stored in plaintext.)*

---

## 4. Configure Render Backend Service (Free Web Service)

1. Create a Web Service on Render (`https://render.com`) connected to your GitHub repo (`render.yaml` is already prepared at repo root):
   - **Root Directory:** `backend`
   - **Runtime:** Python 3 (`PYTHON_VERSION=3.14.0` via `.python-version` / `render.yaml`)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers --forwarded-allow-ips=*`
   - **Health Check Path:** `/api/v1/health`
2. Set these **Environment Variables** in Render Dashboard:
   - `APP_ENV=production`
   - `APP_DEBUG=false`
   - `REPOSITORY_BACKEND=postgresql`
   - `DATABASE_URL=postgresql+psycopg://...neondb?sslmode=require`
   - `DATABASE_POOL_SIZE=3`
   - `DATABASE_MAX_OVERFLOW=5`
   - `JWT_ACCESS_SECRET=<generated secret 1>`
   - `JWT_REFRESH_SECRET=<generated secret 2>`
   - `COOKIE_SAMESITE=lax`
   - `COOKIE_SECURE=true`
   - `FRONTEND_ORIGINS=https://<your-pages-project>.pages.dev` *(exact origin; no `*`, no trailing slash)*
   - `GEOCODING_PROVIDER=nominatim`
   - `GEOCODING_USER_AGENT=BloodBankFinder/1.0 (college-demo; contact=your_email@example.edu)`
3. Wait for deploy to succeed and note your Render backend origin, e.g. `https://blood-bank-finder-api.onrender.com`.

---

## 5. Configure Cloudflare Pages Frontend + Proxy (Free Tier)

1. Create a Pages project on Cloudflare Dashboard (`Workers & Pages -> Create -> Pages -> Connect to Git`).
2. Configure build settings:
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
   - *(Cloudflare Pages automatically bundles `frontend/functions/api/v1/[[path]].ts` along with `dist/`.)*
3. Configure **Build & Runtime Environment Variables** in Cloudflare Pages (`Settings -> Environment variables`):
   - `VITE_API_BASE_URL=/api/v1`
   - `VITE_USE_MOCK_DATA=false`
   - `BACKEND_ORIGIN=https://<your-render-service>.onrender.com` *(used server-side by the Pages Function; no trailing slash)*
4. After Pages finishes deploying (e.g., `https://blood-bank-finder.pages.dev`), verify `FRONTEND_ORIGINS` on Render matches that exact `https://...pages.dev` URL!

---

## 6. Post-Setup Verification Checklist

1. Visit `https://<your-pages-project>.pages.dev/api/v1/health` -> expects HTTP `200` with `"status": "ok"`, `"database": "connected"`.
2. Log in via `/admin/login` -> inspect DevTools `Network` tab to confirm `/api/v1/auth/login` sets `refresh_token` (`HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/api/v1/auth`) and `csrf_token` (`Secure`, `SameSite=Lax`, `Path=/`) on the `pages.dev` origin.
3. Reload `/admin/dashboard` -> confirm `POST /api/v1/auth/refresh` returns `200` and keeps you logged in.
4. Never commit `.env`, database credentials, or real citizen health data.
