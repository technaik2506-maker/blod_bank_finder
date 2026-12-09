# Infrastructure & Zero-Cost Deployment Architecture — Blood Bank Finder

> **Target Use Case:** University third-year project demonstration with **₹0** hosting budget.
> **Deployment Status:** Configuration & CI prepared in Phase 08; public deployment belongs to **Phase 09**.

---

## 1. Selected Zero-Cost Hosting Architecture

| Component | Free-Tier Platform | Role & Configuration |
| :--- | :--- | :--- |
| **Source & CI** | GitHub + GitHub Actions | Monorepo hosting (`main`) and automated verification workflow (`.github/workflows/ci.yml`) running Pytest + Postgres 17 service + TypeScript + Vitest + Vite build + runtime `npm audit`. |
| **Frontend Static SPA** | Cloudflare Pages | Builds `frontend/` (`npm run build` -> `dist/`), served globally over HTTPS with unlimited static bandwidth on the free plan. |
| **Same-Origin API Proxy** | Cloudflare Pages Functions | Catch-all route (`frontend/functions/api/v1/[[path]].ts`) handles `/api/v1/*` on the Pages origin and proxies requests server-side to Render (`BACKEND_ORIGIN`). |
| **Backend REST API** | Render (Free Web Service) | Native Python 3.14 runtime (`render.yaml`, `rootDir: backend`) running FastAPI + Uvicorn (`--workers 1 --proxy-headers`) with `/api/v1/health` check. |
| **Managed Database** | Neon (Free PostgreSQL) | Managed PostgreSQL with TLS (`?sslmode=require`) and `pool_pre_ping=True` + `pool_recycle=300` in SQLAlchemy. |

```mermaid
flowchart LR
    Browser["Browser (SPA on https://app.pages.dev)"]
    PagesStatic["Cloudflare Pages (Static dist/)"]
    PagesFn["Cloudflare Pages Function (/api/v1/* Proxy)"]
    RenderAPI["Render Free Web Service (FastAPI + Uvicorn --workers 1)"]
    NeonDB[("Neon Managed PostgreSQL (?sslmode=require)")]
    Nominatim["OpenStreetMap Nominatim (Geocoding)"]

    Browser -->|"GET /, /search, /staff/*, /admin/*"| PagesStatic
    Browser -->|"Same-Origin /api/v1/* + Cookies + Bearer JWT + X-CSRF-Token"| PagesFn
    PagesFn -->|"HTTPS Fetch (BACKEND_ORIGIN) + Forwarded Headers"| RenderAPI
    RenderAPI -->|"SQLAlchemy 2.x + psycopg3 (TLS)"| NeonDB
    RenderAPI -->|"Throttled Geocoding Queries"| Nominatim
```

---

## 2. Why a Same-Origin Proxy Is Required for Auth & Cookies

Our authentication system uses:
- Short-lived (`15m`) JWT access tokens held in JavaScript memory (`Authorization: Bearer`).
- Long-lived (`7d`) refresh tokens stored in an `HttpOnly` cookie (`refresh_token`, `Path=/api/v1/auth`, `SameSite=lax`, `Secure`).
- Double-submit CSRF protection (`csrf_token`, `Path=/`, echoed as `X-CSRF-Token`).

### Why Direct Cross-Site Requests (`*.pages.dev` -> `*.onrender.com`) Fail
- `*.pages.dev` and `*.onrender.com` belong to different Public Suffixes (cross-site).
- Under `SameSite=Lax`, browsers withhold `refresh_token` and `csrf_token` cookies on cross-site XHR/Axios requests (`POST /api/v1/auth/refresh`, `/logout`).
- Switching to `SameSite=None; Secure` would force reliance on third-party cookies, which modern Chrome, Safari ITP, Edge, and private tabs increasingly block or restrict.

### How Cloudflare Pages Functions Solves This at ₹0
1. The production bundle builds with `VITE_API_BASE_URL=/api/v1` (same origin).
2. `frontend/functions/api/v1/[[path]].ts` intercepts `/api/v1/*` on `https://<project>.pages.dev` and forwards requests to `BACKEND_ORIGIN` (the Render service).
3. The Function strips hop-by-hop headers (`host`, `content-length`, `content-encoding`, etc.), passes `Authorization`, `Cookie`, `X-CSRF-Token`, `Origin`, and `CF-Connecting-IP` (`X-Forwarded-For`), and iterates `getSetCookie()` to append **every** `Set-Cookie` header (both `refresh_token` and `csrf_token`) stripped of any mismatched `Domain=` attribute.
4. Result: To the browser, all API traffic and cookies are strictly **first-party same-origin** over HTTPS, keeping `SameSite=Lax` + `Secure` intact with zero paid custom domains or paid reverse proxies.

---

## 3. Docker Decision & Production FastAPI Command

- **Is Docker required?** **No.** Neither this local Windows 11 development workstation nor our chosen deployment platforms require Docker:
  - Render natively builds Python apps from `backend/requirements.txt` and `backend/.python-version` (`3.14.0`).
  - Cloudflare Pages builds Node/Vite directly and Neon provides managed PostgreSQL.
  - Adding Docker would introduce unnecessary maintenance overhead without improving zero-cost hosting compatibility.
- **Production Start Command (`render.yaml`):**
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers --forwarded-allow-ips=*
  ```
- **Network Exposure Policy:** Neon PostgreSQL connections require TLS (`?sslmode=require`) and a private database credential string stored solely in Render's secret environment panel. PostgreSQL ports are never exposed through the frontend or proxy.

---

## 4. Login Rate Limiter Evaluation

`SlidingWindowRateLimiter` (`backend/app/core/rate_limit.py`) is an in-process, thread-safe deque rate limiter keyed by `f"{client_host}:{normalized_username}"` (default: 5 login attempts per 60 seconds).

- **Suitability for Single-Instance Free Tier:** **Acceptable.** Render's free web service provides 512 MB RAM and runs `--workers 1` (`uvicorn` single worker), so all requests hit the same process memory. Adding Redis is unnecessary and would introduce paid hosting or additional external failure modes.
- **Known Limitation & Scaling Path:** When Render spins down (sleeps) and restarts, in-memory rate-limit counters reset. If the app ever scales to multiple backend workers or replicas in the future, replace `SlidingWindowRateLimiter` with a Redis-backed or PostgreSQL-backed rate limiter behind a shared store interface.

---

## 5. Free-Tier Limitations & Risk Mitigation

| Service | Free-Tier Limitation | Impact on College Demo / Viva |
| :--- | :--- | :--- |
| **Render Web Service** | Spins down after ~15 minutes of inactivity; 512 MB RAM; limited monthly free compute hours. | First request after idle sleep experiences a **30–60 second cold start** (proxy returns `502 UPSTREAM_UNAVAILABLE` if Render takes longer than Cloudflare's fetch timeout; retrying wakes it). Always open `/api/v1/health` 2 minutes before your viva! |
| **Neon PostgreSQL** | Auto-suspends compute after ~5 minutes idle; 0.5 GB storage; CU-hour monthly quota. | First DB query after suspend takes ~1–3s (`pool_pre_ping=True` + `pool_recycle=300` handle reconnects automatically). Keep pool sizes small (`DATABASE_POOL_SIZE=3`, `MAX_OVERFLOW=5`). |
| **Cloudflare Pages + Functions** | Unlimited static assets, but Pages Functions free plan is capped at 100,000 requests/day. | Plenty for a university viva, though not designed for high-volume public scraping. |
| **Nominatim Geocoding** | Shared public OSM API limited to ~1 request/second with no SLA. | Cached per city/pincode (`GEOCODING_CACHE_TTL_SECONDS=3600`), throttled (`1 req/s`), and backed by browser GPS fallback. |
| **Pricing / Policy Changes** | Free tiers can alter limits, pause idle projects, or discontinue free plans without long notice. | App remains portable across any standard Python ASGI host + PostgreSQL 17 server + static CDN. |

### Importance of a Local Presentation Backup
Because free cloud hosting depends on internet access, external Nominatim availability, and Render/Neon wake-up times, **always keep a tested local copy ready on your Windows laptop before your university viva**:
- Local PostgreSQL 17 (`blood_bank_finder`), backend `.venv`, and frontend `dist/` / `vite` work 100% offline for GPS coordinates, staff updates, and admin demos (and require no cold-start delay).
