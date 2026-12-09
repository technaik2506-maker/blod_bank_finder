# Security Review — Blood Bank Finder (Phase 07)

> **Disclaimer:** This review documents security controls, audit findings, fixes implemented during Phase 07, and remaining operational risks for a third-year university full-stack application. It does **not** claim formal security certification or that all possible vulnerabilities are eliminated.

---

## 1. Threat Area Assessment

| Risk Category | Status | Verified Controls & Evidence |
| :--- | :--- | :--- |
| **Broken Access Control** | Mitigated | All `/staff/*` and `/admin/*` endpoints require server-verified Bearer JWT access tokens (`require_staff`, `require_admin`), check `user.is_active` against PostgreSQL on every request, and reject unauthenticated (`401`) or unauthorized (`403`) access. No public staff/admin registration endpoint exists; first admin is bootstrapped strictly via `app.cli.create_admin`. |
| **IDOR (Insecure Direct Object References)** | Mitigated | Staff routes (`/api/v1/staff/blood-stock`, `/staff/stock-history`) accept **zero** `blood_bank_id` parameters in path, query, or body; `StockService` derives `current_user.blood_bank_id` strictly from the DB user row. Verified via direct API test injecting another bank's ID into the JSON body. |
| **Injection (SQL / Command)** | Mitigated | All database queries use SQLAlchemy 2.x parameterized ORM statements (`select`, bound parameters) without raw string interpolation; PostgreSQL `JSONB` audit payloads and search inputs are Pydantic-validated. AST scan confirmed zero `eval`, `exec`, or `shell=True` calls. |
| **Cross-Site Scripting (XSS)** | Mitigated | React escapes all rendered text nodes; AST/regex scan confirmed zero `dangerouslySetInnerHTML` usage. In Phase 07, `BloodBankCard` also enforces an explicit `^https?://` check on `directions_url` and sanitizes `tel:` characters. |
| **Cross-Site Request Forgery (CSRF)** | Mitigated | Cookie-authenticated endpoints (`POST /auth/refresh`, `POST /auth/logout`) enforce constant-time (`secrets.compare_digest`) double-submit validation matching the `X-CSRF-Token` header against the `csrf_token` cookie (`Path="/"`), while state-changing staff/admin endpoints authenticate via in-memory `Authorization: Bearer` tokens (immune to ambient cookie CSRF). |
| **Authentication & Session Security** | Mitigated | Passwords hashed with Argon2id (`time_cost=3`, `memory_cost=65536`, `parallelism=4`, `8–128` non-whitespace chars). Access JWTs (`15m`) are kept in JS memory only (never `localStorage`/`sessionStorage`). Refresh tokens (`7d`, `HttpOnly`, `Path=/api/v1/auth`) store only SHA-256 hashes in `auth_sessions` with atomic rotation and family-wide reuse detection. Phase 07 normalized login rate-limit keys and balanced missing-user Argon2 verification timing. |
| **Sensitive Data Exposure** | Mitigated | `password_hash`, raw refresh tokens, JWT secrets, and DB passwords are never serialized in API schemas (`/auth/me`, `/admin/staff`, `/staff/stock-history`) or logs; `.env` files are gitignored and untracked. Production config validator fails fast if secrets are missing, placeholder (`CHANGE_ME*`), shorter than 32 chars, or identical. |
| **Error Handling & Information Leakage** | Mitigated | Centralized exception handlers in `backend/app/core/exceptions.py` return uniform JSON error envelopes (`{ error: { code, message, details } }`) and log unexpected exceptions server-side without returning stack traces or DB internals to clients. |
| **CORS & Security Headers** | Mitigated | CORS explicitly allows only configured `FRONTEND_ORIGINS` (stripping `*` in production) with `allow_credentials=True` and restricted methods/headers. Verified disallowed origins receive no `Access-Control-Allow-Origin`. `SecurityHeadersMiddleware` sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy`. |
| **Dependency Vulnerabilities** | Reviewed | `npm audit --omit=dev`: **0 vulnerabilities** in production frontend runtime packages. DevDependencies carry 6 `vitest`/`esbuild`/`tinypool` advisories requiring a breaking `vitest@5.x` upgrade (dev/test tooling only, not shipped in `dist/`). Backend packages are current pins (`fastapi 0.166.0`, `pyjwt 2.15.1`, `argon2-cffi 25.1.0`, `sqlalchemy 2.1.10`). |

---

## 2. Security Fixes Applied in Phase 07

1. **Username Case/Whitespace Rate-Limit Normalization (`auth.py`):** Prevented attackers from bypassing the 5-attempts/60s sliding-window login throttle via `"Admin"`, `"admin"`, or `" admin "`.
2. **Missing-User Timing Side-Channel Mitigation (`auth_service.py`):** Executed dummy Argon2id verification when a username is not found so invalid usernames do not respond significantly faster than valid usernames with wrong passwords.
3. **Strict Phone & Whitespace Boundary Validation (`schemas/blood_bank.py`, `BloodBankFormPage.tsx`, `AdminStaffPage.tsx`):** Required `>= 7` digits in phone numbers, stripped bank names/addresses prior to length checks, guarded non-integer `:id` edit routes, and rejected whitespace-only passwords client-side.
4. **External Link URI Scheme Validation (`BloodBankCard.tsx`):** Restricted `directions_url` links to `http://` / `https://` schemes and cleaned `tel:` attributes.

---

## 3. Remaining Risks & Operational Recommendations (Phases 08–10)

1. **In-Memory Login Rate Limiter & Geocoding Cache:** `SlidingWindowRateLimiter` and `NominatimGeocodingProvider` caches live in single-process memory. Multi-worker production deployments (e.g., multiple Gunicorn/Uvicorn workers) should move rate-limiting state to Redis or PostgreSQL, and account for reverse-proxy `X-Forwarded-For` headers when identifying client IPs (never blindly trusting spoofable headers without trusted proxy config).
2. **HTTPS / `Secure` Cookies & HSTS:** Local development uses HTTP (`localhost`). Production deployment (Phase 08–09) must set `APP_ENV=production`, terminate TLS at the reverse proxy (enabling `Secure` cookies and `Strict-Transport-Security`), and serve frontend + `/api/v1` under a same-site domain.
3. **Password Lockout / Monitoring & Token Revocation Window:** While refresh tokens are revoked immediately on logout or reuse detection, existing 15-minute access JWTs remain statelessly valid until expiration unless `user.is_active` is set to `false` (checked on every protected request via DB lookup).
4. **Dev-Only Dependency Advisories (`vitest`/`esbuild`):** Schedule a planned upgrade from Vitest `2.x` to `5.x` cleanly when ready to absorb breaking test-runner API changes; ensure the Vite dev server is never exposed publicly in production (serve static `dist/` assets instead).
5. **External Geocoding Availability:** Public Nominatim enforces strict `1 req/sec` usage limits; sustained traffic should configure a dedicated or commercial geocoding backend via the existing `GeocodingProvider` abstraction.
