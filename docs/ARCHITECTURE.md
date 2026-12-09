# System Architecture — Blood Bank Finder

## 1. Architectural Overview

**Blood Bank Finder** follows a clean, modular **three-tier client–server architecture** designed for clarity, security, and maintainability:

1. **Presentation Layer (React SPA):** Single-page web application built with React, Vite, TypeScript, Tailwind CSS, React Router, Axios, and React-Leaflet.
2. **Application & API Layer (FastAPI REST Backend):** Modular Python service exposing versioned REST endpoints under `/api/v1/`, enforcing validation, business logic, RBAC, Haversine distance filtering, and external geocoding integration.
3. **Persistence Layer (PostgreSQL + Alembic):** Normalized relational database storing users, blood banks, per-group blood stock, and immutable stock update audit logs.

External services integrate cleanly at well-defined boundaries:
- **Geocoding Service (Backend-side Adapter):** Converts seeker city/pincode queries into geographic coordinates `(latitude, longitude)` behind an abstract provider interface with caching and rate-limit protection.
- **OpenStreetMap Tile Service (Browser-side via Leaflet):** Renders interactive maps directly in the browser with mandatory attribution and usage policy compliance.

```mermaid
flowchart LR
    Browser["Browser Client (React + Vite + Leaflet)"]
    OSM["OpenStreetMap Tile Server"]
    API["FastAPI Backend (/api/v1/)"]
    Geo["Geocoding Provider (Nominatim / Configurable Adapter)"]
    DB["PostgreSQL Database"]

    Browser -->|"HTTPS REST JSON + HttpOnly Cookies"| API
    Browser -->|"HTTPS Map Tile Requests"| OSM
    API -->|"HTTPS Geocode Query (Cached & Throttled)"| Geo
    API -->|"SQLAlchemy Parameterized Queries"| DB
```

---

## 2. Component Responsibilities & Communication Flow

### 2.1 React Frontend (`frontend/`)
- **Responsibilities:**
  - Render responsive, accessible UI across Seeker, Staff, and Admin views.
  - Capture seeker search inputs (blood group, radius `5`/`10`/`25` km, browser GPS coordinates or city/pincode string).
  - Synchronize search results list with interactive React-Leaflet map markers and popups.
  - Display server-computed freshness indicators (`"MAY BE OUTDATED"`), phone `tel:` links, external map directions links, the mandatory public disclaimer, and India's national emergency number (`112`).
  - Manage client-side session state via `AuthContext` (calling `/api/v1/auth/me`, `/login`, `/refresh`, `/logout` without ever storing raw JWTs in `localStorage`).
- **Communication:** Uses a centralized Axios instance configured with `baseURL` (`/api/v1`), `withCredentials: true` (to send/receive `HttpOnly` cookies), CSRF header attachment, and normalized error handling.

### 2.2 FastAPI Backend (`backend/`)
- **Responsibilities:**
  - Expose RESTful JSON endpoints under `/api/v1/`.
  - Validate all request payloads and query parameters using Pydantic v2 schemas.
  - Execute business rules in a dedicated `services/` layer (radius search, Haversine calculation, server-side 24-hour staleness check, transactional stock updates, bank/staff provisioning).
  - Isolate SQLAlchemy ORM database access in a `repositories/` layer.
  - Enforce authentication, RBAC (`admin`, `staff`), CSRF validation, and auth rate limiting.
- **Separation of Concerns:** Routes handle HTTP transport only; services handle business rules and transactions; repositories handle parameterized SQL queries; models define relational tables.

### 2.3 PostgreSQL Database
- **Responsibilities:**
  - Persist `users`, `blood_banks`, `blood_stock`, and `stock_update_logs`.
  - Enforce structural invariants at the database level (foreign keys, unique constraints, non-negative stock check constraints, coordinate bounds, valid blood groups, and role/bank consistency).
  - Guarantee ACID transactions for stock updates and bank creation.
  - Managed via Alembic schema migrations.

### 2.4 Authentication & Authorization Layer
- **Responsibilities:**
  - Authenticate Staff and Admin users via Argon2id password verification.
  - Issue short-lived Access JWT and longer-lived Refresh JWT inside `HttpOnly` cookies.
  - Validate user identity, `is_active` status, and role permissions on every protected endpoint via FastAPI dependencies (`get_current_user`, `require_staff`, `require_admin`).
  - Derive `blood_bank_id` exclusively from the authenticated staff user's database record — never from client-supplied request parameters or bodies.

### 2.5 Geocoding Service (Backend Adapter)
- **Responsibilities:**
  - Translate manual city/pincode strings into `(latitude, longitude)` and a normalized `display_name`.
  - Abstract the underlying provider behind a Python protocol/interface (`GeocodingProvider`) so the implementation can be swapped without modifying search business logic.
  - Apply in-memory/TTL caching, request timeouts, rate-limit protection, and clear error mapping.

### 2.6 OpenStreetMap Tile Service
- **Responsibilities:**
  - Supply raster map tiles directly to React-Leaflet in the user's browser.
  - Displays attribution: `© OpenStreetMap contributors`.
  - Respects OSM Tile Usage Policy (no bulk tile scraping, standard Leaflet caching).

### 2.7 End-to-End Request & Response Lifecycle
1. User triggers an action in the browser (e.g., searches for `O+` within `10 km`, or staff submits updated stock).
2. Axios sends an HTTPS request to `/api/v1/...` (including `HttpOnly` cookies and `X-CSRF-Token` for authenticated state changes).
3. FastAPI CORS and security middleware validate origin and headers.
4. FastAPI dependency injection resolves DB session, authenticates the JWT cookie (if protected), checks `user.is_active`, and validates RBAC role.
5. Pydantic validates and coerces input parameters/body.
6. The route invokes the appropriate service method (e.g., `SearchService`, `StockService`, `AdminService`).
7. The service coordinates external adapters (if geocoding is needed) and repository calls inside a database session/transaction.
8. SQLAlchemy executes parameterized queries against PostgreSQL and maps rows back to domain/ORM objects.
9. The service computes derived fields (distance in km, `is_outdated` flag from server UTC time, `directions_url`) and returns data to the route.
10. FastAPI serializes the response via a Pydantic response schema (filtering out sensitive fields like `password_hash`) and returns HTTP JSON to Axios, which updates React state and UI.

---

## 3. Location & Geocoding Architecture

### 3.1 Seeker Location Input Modes
1. **Browser GPS (`navigator.geolocation.getCurrentPosition`):**
   - Triggered only on explicit user click (e.g., "Use My Location") — never continuously tracked.
   - Frontend passes validated `lat` and `lng` query parameters to `GET /api/v1/blood-banks/search`.
   - Handles browser-level errors cleanly: permission denied, position unavailable, and timeout.
2. **Manual City or Pincode:**
   - Frontend sends `location` query string (e.g., `"Pune"` or `"411001"`) to `GET /api/v1/blood-banks/search`.
   - Backend geocodes the string via the configured `GeocodingProvider` before running distance calculations.
   - Seeker coordinates are used ephemerally for the request and are **not persisted** in the database.

### 3.2 Geocoding Provider Adapter & Usage Policies
- **Interface:** `GeocodingProvider.geocode(query: str) -> GeocodeResult`
- **Initial Development Provider:** OpenStreetMap **Nominatim** REST API (`https://nominatim.openstreetmap.org/search`), configured with:
  - Descriptive `User-Agent` header identifying the application and contact email (required by Nominatim policy).
  - Country bias configurable via environment (`DEFAULT_COUNTRY_CODE=in`) to prioritize Indian cities and 6-digit pincodes.
  - **Rate Limiting:** Outbound throttle (max 1 request/second for Nominatim public API) to comply with fair-use limits.
  - **Caching:** Normalized query TTL cache (e.g., `TTLCache` keyed by lowercase trimmed query) so repeated searches for `"411001"` or `"Mumbai"` do not hit the external provider repeatedly.
- **Production Note:** Public Nominatim is intended for low-volume/development usage and does not guarantee unlimited production SLAs. Because geocoding sits behind `GeocodingProvider`, production deployments can switch via environment configuration to a dedicated/commercial provider (e.g., self-hosted Nominatim, LocationIQ, OpenCage, or Google Geocoding) without touching route or search code.

### 3.3 Handling Geocoding Errors & Ambiguity
| Scenario | Backend Behavior | HTTP Status | Frontend UX |
| :--- | :--- | :--- | :--- |
| Empty or malformed query | Pydantic rejects blank/too-short query | `422` | Inline validation message |
| No location found for city/pincode | Raise `LocationNotFoundError` | `404` | Prompt user to check spelling or try pincode/city |
| Ambiguous location (multiple distinct high-rank matches with different coordinates) | Return structured `AMBIGUOUS_LOCATION` error with up to 5 candidate labels (or select top match if one dominates and echo `resolved_location`) | `400` / `200` (with `resolved_location`) | Display resolved place name above results (and allow candidate selection if ambiguous) |
| Geocoding provider timeout / rate limit / 5xx | Catch HTTP/timeout exceptions, log warning, raise `GeocodingUnavailableError` | `503` | Friendly retry message + option to use GPS |

> **Design Decision on Ambiguity:** For city/pincode searches, the backend will return the highest-confidence match inside the configured country bias **and** always include `resolved_location: { query, display_name, latitude, longitude }` in the search response so the UI and map marker clearly show the exact area searched. If two or more top results belong to completely different regions with equal importance and the query is non-numeric, the backend may return `400 AMBIGUOUS_LOCATION` with candidate suggestions (`"Please specify city and state, e.g. Aurangabad, Maharashtra vs Aurangabad, Bihar"`).

### 3.4 Geographical Distance & Filtering (Haversine)
- Bank coordinates (`latitude`, `longitude`) are entered and verified by the Administrator when creating/editing a blood bank.
- Never compare textual addresses to estimate distance.
- **Calculation Pipeline:**
  1. Compute a fast SQL latitude/longitude bounding box around `(search_lat, search_lng)` for `radius_km` to filter candidate active banks at the DB level.
  2. Join `blood_stock` for the requested `blood_group` where `units_available > 0`.
  3. Compute exact great-circle distance in kilometers using the **Haversine formula**:
     $$a = \sin^2\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta\lambda}{2}\right), \quad d = 2R \cdot \text{atan2}(\sqrt{a}, \sqrt{1-a})$$
     where $R = 6371.0\text{ km}$, and $\phi, \lambda$ are latitude and longitude in radians.
  4. Filter strictly to `d <= radius_km` (`5`, `10`, or `25` km; default `10`).
  5. Sort results by `distance_km` ascending (tie-break by `units_available` descending, then `name` ascending).
  6. Compute `is_outdated = (now_utc - stock_last_updated_at) > timedelta(hours=24)` on the server.

---

## 4. Authentication & Authorization Architecture

### 4.1 Hybrid Token Strategy: In-Memory Access JWT + HttpOnly Refresh Cookie + CSRF Protection
To combine strong XSS resilience with clean SPA authorization:

1. **Access Token (Returned in JSON, Held in Frontend Memory Only):**
   - Signed JWT (`HS256` with `JWT_ACCESS_SECRET` from environment, distinct from refresh secret).
   - Sent by the frontend via `Authorization: Bearer <access_token>` (never persisted in `localStorage` or `sessionStorage`).
   - Claims: `sub` (user ID), `role` (`admin` | `staff`), `type: "access"`, `iss`, `aud`, `iat`, `exp`, `jti`.
   - Short lifetime: **15 minutes** (`ACCESS_TOKEN_EXPIRE_MINUTES=15`).
2. **Refresh Token (`refresh_token` HttpOnly Cookie):**
   - Signed JWT (`HS256` with `JWT_REFRESH_SECRET` from environment).
   - Claims: `sub` (user ID), `type: "refresh"`, `fam` (session family ID), `iss`, `aud`, `iat`, `exp`, `jti`.
   - Longer lifetime: **7 days** (`REFRESH_TOKEN_EXPIRE_DAYS=7`).
   - Cookie Attributes: `HttpOnly=True`, `SameSite="lax"` (`COOKIE_SAMESITE`), `Secure=True` in production (`COOKIE_SECURE`), `Path="/api/v1/auth"`.
   - **Database Persistence (`auth_sessions`):** Only the SHA-256 hash (`token_hash`) and `token_jti` are stored in PostgreSQL — raw refresh tokens are never persisted.
   - **Rotation & Reuse Detection:** Every `POST /api/v1/auth/refresh` atomically revokes the used session (`revoked_reason="rotated"`) and issues a new refresh token in the same `family_id`. Replaying an already-revoked token triggers family-wide revocation (`revoked_reason="reuse_detected"`) and returns `401 REFRESH_TOKEN_REUSED`.
3. **CSRF Protection (Double-Submit Cookie on Cookie Endpoints):**
   - Login and refresh set a readable `csrf_token` cookie (`Path="/"`, `HttpOnly=False`, `SameSite="lax"`, `Secure` in prod) so the SPA can read it via `document.cookie` across all frontend routes and echo it to `/api/v1/auth/*`.
   - Cookie-authenticated state-changing endpoints (`POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`) verify `X-CSRF-Token` header equals `csrf_token` cookie using constant-time `secrets.compare_digest`.
4. **Password Policy & Hashing:**
   - Passwords require 8–128 non-whitespace characters and are hashed using **Argon2id** (`argon2-cffi`, `time_cost=3`, `memory_cost=65536`, `parallelism=4`).
5. **Admin Bootstrap CLI:**
   - Initial admin accounts are created strictly via `python -m app.cli.create_admin --username <name>` (interactive `getpass` or `--password-stdin`), with duplicate-bootstrap protection and zero public HTTP registration.

### 4.2 Role-Based Access Control (RBAC) & Bank Isolation
- **Public (`seeker`):** Unauthenticated access to `GET /api/v1/health` and `GET /api/v1/blood-banks/search`.
- **Authenticated Dependency (`get_current_user`):**
  1. Extracts the Bearer `access_token` from the `Authorization` header.
  2. Verifies JWT signature, expiry, and `type == "access"`.
  3. Queries `users` table by `id` (`sub`).
  4. Rejects with `401` if user not found, or `403` (`ACCOUNT_INACTIVE`) if `user.is_active` is `False`.
- **Role Guards:**
  - `require_staff`: Ensures `current_user.role == "staff"` AND `current_user.blood_bank_id is not None`.
  - `require_admin`: Ensures `current_user.role == "admin"`.
- **Critical Staff Isolation Rule:**
  - Staff routes (`/api/v1/staff/blood-stock`, `/api/v1/staff/stock-history`) accept **zero** `blood_bank_id` parameters in path, query, or request body.
  - The service always scopes queries and updates to `current_user.blood_bank_id`, making cross-bank access impossible by construction.
- **Rate Limiting:**
  - `POST /api/v1/auth/login` is rate-limited (e.g., max 5 failed/total attempts per minute per IP + username) returning `429 Too Many Requests` to mitigate brute-force attacks.

---

## 5. Proposed Monorepo Folder Structure

> **Note:** This structure defines the Phase 02–04 scaffolding plan. No application source files are created in Phase 01.

```text
blood-bank-finder/
├── .gitignore                        # Ignores .env, venv, node_modules, dist, __pycache__, etc.
├── README.md                         # Project overview, setup, and links to docs
├── PROJECT_CONTEXT.md                # Master requirements, roles, and governance rules
├── DEVELOPMENT_PLAN.md               # Phase 00–10 tracker and status
├── TESTING.md                        # Test execution logs and verification reports (Phase 07)
│
├── docs/
│   ├── ARCHITECTURE.md               # System, location, auth, security, and folder architecture
│   ├── DATABASE_DESIGN.md            # Schema, ER diagram, constraints, indexes, transactions
│   ├── API_DOCUMENTATION.md          # Complete /api/v1/ REST contract specification
│   └── DATA_FLOW.md                  # End-to-end workflows and Mermaid sequence diagrams
│
├── frontend/                         # React + Vite + TypeScript + Tailwind SPA (Phase 02)
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   ├── .env.example
│   └── src/
│       ├── main.tsx                  # Application entry point
│       ├── App.tsx                   # Root app wrapper (AuthProvider + Router)
│       ├── routes/                   # Route definitions and ProtectedRoute / RoleGuard
│       ├── layouts/                  # PublicLayout, DashboardLayout (header, disclaimer, nav)
│       ├── pages/                    # SeekerSearchPage, LoginPage, StaffDashboardPage, AdminDashboardPage
│       ├── components/               # Reusable UI: SearchForm, BankCard, BankMap, StockTable, Modals, Badges
│       ├── context/                  # AuthContext (session state, login/logout/refresh)
│       ├── hooks/                    # Custom hooks: useGeolocation, useBloodSearch, useAuth
│       ├── services/                 # Axios client, searchService, authService, staffService, adminService
│       ├── types/                    # TypeScript interfaces & BloodGroup unions matching API contracts
│       ├── utils/                    # Formatters (timestamps, distances), Google/OSM directions URL builder
│       └── test/                     # Vitest setup and unit/component tests
│
└── backend/                          # Python + FastAPI + SQLAlchemy + Alembic (Phase 03–04)
    ├── pyproject.toml / requirements.txt
    ├── alembic.ini
    ├── .env.example
    ├── alembic/                      # Database migration scripts
    │   ├── env.py
    │   └── versions/
    ├── app/
    │   ├── __init__.py
    │   ├── main.py                   # FastAPI app factory, CORS, exception handlers, router registration
    │   ├── core/                     # Settings (Pydantic BaseSettings), security (Argon2/JWT), constants
    │   ├── db/                       # SQLAlchemy Base, engine, sessionmaker, get_db_session, health probe
    │   ├── middleware/               # Security headers, CSRF validation (Phase 05), rate limiting (Phase 05)
    │   ├── models/                   # Domain entities (domain.py) + SQLAlchemy ORM models (orm.py)
    │   ├── schemas/                  # Pydantic v2 request/response DTOs
    │   ├── repositories/             # Repository protocols, SqlAlchemy* repositories, InMemory* test store
    │   ├── services/                 # Business logic (search, geocoding, stock, admin)
    │   ├── api/
    │   │   ├── deps.py               # Auth & RBAC dependencies (get_current_user, require_staff, require_admin)
    │   │   └── v1/
    │   │       ├── router.py         # Aggregates v1 routers under /api/v1
    │   │       ├── health.py         # GET /health
    │   │       ├── search.py         # GET /blood-banks/search
    │   │       ├── auth.py           # /auth/login, /refresh, /logout, /me
    │   │       ├── staff.py          # /staff/blood-stock, /staff/stock-history
    │   │       └── admin.py          # /admin/blood-banks/*, /admin/staff/*
    │   └── utils/                    # Haversine formula, time/freshness helpers
    └── tests/                        # Pytest suite (unit, API integration, auth/RBAC/IDOR security)
        ├── conftest.py
        ├── unit/
        └── integration/
```

---

## 6. Security & Data Integrity Controls

| Threat / Risk | Architectural Safeguard |
| :--- | :--- |
| **Unauthorized stock modifications** | Protected by `require_staff` JWT + active-user check + CSRF validation + `Argon2id` password security. Public/admin users cannot call staff stock mutation endpoints. |
| **Cross-bank access (IDOR)** | Staff endpoints take **no** bank ID from request path/query/body. `blood_bank_id` is resolved strictly from `current_user.blood_bank_id` on the server. |
| **Unauthorized admin operations** | All `/api/v1/admin/*` routes enforce `require_admin` dependency (`current_user.role == "admin"` and `is_active == True`). Staff accounts have no admin permissions and public registration does not exist. |
| **Invalid stock values** | Pydantic rejects negative integers, floats, strings, or missing blood groups (`422`). PostgreSQL `CHECK (units_available >= 0)` and valid blood group check constraints enforce integrity even at DB level. |
| **SQL injection** | All database interactions use SQLAlchemy ORM parameterized queries; zero string-interpolated raw SQL. |
| **Duplicate usernames** | Unique constraint `uq_users_username` on `users(username)` + service-level pre-check returning `409 Conflict`. |
| **Duplicate blood group records** | Unique constraint `uq_blood_stock_bank_group` on `(blood_bank_id, blood_group)` + atomic creation of the exact 8 groups on bank creation. |
| **Accidental credential exposure** | Passwords hashed with Argon2id; Pydantic response schemas explicitly omit `password_hash`; `.env` excluded via `.gitignore`; `JWT_SECRET_KEY` read only from environment; error handlers sanitize internal exceptions. |

### Transactional Stock Update & Audit Plan
1. Staff submits updated quantities for their bank via `PUT /api/v1/staff/blood-stock`.
2. Service opens a single PostgreSQL transaction (`with db.begin()`).
3. Repository acquires row locks (`SELECT ... FOR UPDATE`) on the bank's 8 `blood_stock` rows.
4. Service snapshots `old_values` (`{"A+": 4, ...}`), validates `new_values` (`>= 0` integers), updates modified `blood_stock` rows and their `updated_at` timestamps.
5. Service updates `blood_banks.stock_last_updated_at = utc_now`.
6. Service inserts one row into `stock_update_logs` with `blood_bank_id`, `user_id`, `old_values`, `new_values`, and `updated_at`.
7. Transaction commits atomically; if any step fails, the entire transaction rolls back so `stock_last_updated_at` and audit logs remain 100% consistent with `blood_stock`.

---

## 7. Unresolved / Deferred Architectural Decisions (To Finalize in Later Phases)

1. **Same-Origin Proxy vs Cross-Origin Cookie Deployment (Phase 08/09):**
   - In local dev, Vite proxy (`/api` -> FastAPI) keeps cookies same-origin (`SameSite=Lax`). In production, serving frontend and backend under the same domain via Nginx/reverse proxy is preferred so `SameSite=Lax` + `Secure` works seamlessly without third-party cookie restrictions.
2. **Rate Limiter & Cache Store (Phase 03/08):**
   - Single-instance in-memory TTL cache and sliding-window rate limiter are sufficient for university deployment and simple viva explanation; if multi-worker deployment is chosen in Phase 08, a shared Redis store or DB-backed limiter should be evaluated.
3. **Production Geocoding Provider (Phase 08/09):**
   - Nominatim works for development/demo with 1 req/s throttling and caching; if higher concurrent traffic is expected in deployment, swap `GeocodingProvider` via config to a commercial/hosted geocoding endpoint.
