# Testing Report — Blood Bank Finder (Phase 07)

> **Scope:** Full-application verification across FastAPI backend, PostgreSQL 17.12 schema/transactions, React/Vite frontend, dependency/static analysis, responsive viewports (`375px`–`1920px`), and live end-to-end user journeys using fictional test records.

---

## 1. Automated Test Summary

| Suite | Environment | Command | Result | Scope Covered |
| :--- | :--- | :--- | :--- | :--- |
| **Backend Unit & Integration** | Python 3.14, Pytest 9.2.0, PostgreSQL 17.12 (`blood_bank_finder_test`) | `.\.venv\Scripts\python.exe -m pytest -v` (with `TEST_DATABASE_URL` set to `blood_bank_finder_test`) | **49 passed, 0 failed** (1 `starlette.testclient` httpx deprecation warning) | Search, geocoding adapter, Haversine, staleness/future timestamps, Pydantic validation, Alembic migrations, PostgreSQL constraints/JSONB/locking, Auth/JWT/CSRF/RBAC, IDOR, concurrency, rate limiting |
| **Frontend Unit & Component** | Vitest 2.1.9, React Testing Library, jsdom | `npm.cmd test` | **23 passed, 0 failed** across 4 test files | Mock services (`6`), API integration & token/refresh/CSRF/errors (`8`), UI flows & 403 guards (`4`), Phase 07 security & edge-case regressions (`5`) |
| **TypeScript Strict Check** | TypeScript 5.7 | `.\node_modules\.bin\tsc.cmd --noEmit` | **0 errors** (exit code `0`) | Strict frontend type checking across all `.ts` / `.tsx` modules |
| **Frontend Production Build** | Vite 6.4.6 | `npm.cmd run build` | **Succeeded** (`6.71s`) | `dist/index.html` (`0.77 kB`), CSS (`40.55 kB`), JS (`505.36 kB` — Rollup >500 kB informational chunk notice) |

> **Database Safety:** All destructive automated tests executed exclusively against the isolated `blood_bank_finder_test` database with an explicit guard refusing any DB name without `"test"`. The development database (`blood_bank_finder`) was left clean (`0` banks, `0` users) after E2E teardown.

---

## 2. Backend & Database Verification Coverage

### Verified Scenarios (49/49 Pytest Cases)
- **Public Search (`GET /api/v1/blood-banks/search`):**
  - Validated all 8 blood groups, radii (`5`, `10`, `25`), rejection of invalid radii (`15` -> `400 INVALID_RADIUS`), invalid blood groups (`X+` -> `422`), out-of-range coordinates (`lat=95` -> `422`), partial GPS (`400`), conflicting GPS + city (`400`), and missing location (`400`).
  - Verified Haversine distance sorting, radius filtering, exclusion of `is_active = false` banks and zero-stock rows, `> 24h` `"is_outdated": true`, future stock timestamps safely treated as `"is_outdated": true`, and Nominatim geocoding timeout/429/ambiguous/not-found errors.
- **Database Integrity & Transactions (PostgreSQL 17.12):**
  - Confirmed Alembic `upgrade -> downgrade -1 -> upgrade head` round-trip.
  - Verified every created bank initializes **exactly 8** `blood_stock` rows (`uq_blood_stock_bank_group`), non-negative integer constraint, unique username constraint, role-bank check constraint, and JSONB `stock_update_logs` storage.
  - Confirmed transactional rollback on simulated audit log insertion failure, preservation of all 8 stock rows and audit logs when a bank is deactivated, and concurrent multi-threaded `PUT /api/v1/staff/blood-stock` updates under `SELECT ... FOR UPDATE` row locking (`200`/`200` with complete sequential audit entries).
- **Auth, RBAC, IDOR & Rate Limiting:**
  - Verified Argon2id password verification, timing-mitigated lookup when user is absent, invalid/expired/wrong-type JWT rejection, atomic refresh-token rotation, family-wide reuse revocation (`REFRESH_TOKEN_REUSED`), logout session revocation, CSRF double-submit rejection on missing/mismatched `X-CSRF-Token`, inactive user blocking (`403 ACCOUNT_INACTIVE`), case/whitespace-normalized login rate limiting (`429`), CORS origin enforcement, and direct API IDOR resistance (`blood_bank_id` injected into staff stock payload is ignored).

---

## 3. Static Analysis & Dependency Audits

- **Backend AST Static Audit:**
  - Bare `except:` clauses in `backend/app/`: **0**.
  - Unused imports in `backend/app/`: **0**.
  - `eval`/`exec`/`breakpoint` calls: **0** (only CLI stdout `print()` calls in `app/cli/create_admin.py`).
- **Frontend Static Audit:**
  - `console.log`, `debugger`, `localStorage.setItem`, `sessionStorage.setItem`, `dangerouslySetInnerHTML`: **0 occurrences** in `frontend/src/`.
- **NPM Audit:**
  - Production dependencies (`npm.cmd audit --omit=dev`): **0 vulnerabilities**.
  - DevDependencies (`npm.cmd audit`): **6 dev-only advisories** affecting `vitest`/`vite-node`/`esbuild`/`@vitest/mocker`/`tinypool` (requires major upgrade to `vitest@5.x`, deferred per dependency compatibility policy).

---

## 4. Responsive Layout & Live End-to-End Verification

### Live E2E Workflow (FastAPI + PostgreSQL 17.12 + Vite React)
Executed in Chromium against `http://localhost:5173` -> `http://localhost:8000/api/v1` using fictional test entities (`Phase07 Fictional Bank One`, `Phase07 Fictional Bank Two`, `p7_e2e_admin`, `p7_staff_one`, `p7_staff_two`):
1. Admin authenticated via `/admin/login`; session restored across browser reload.
2. Created two fictional blood banks and two staff accounts (`p7_staff_one` -> Bank One, `p7_staff_two` -> Bank Two); logged out.
3. `p7_staff_one` logged in -> confirmed scoped strictly to Bank One -> updated `O+` (`18`) and `B+` (`7`) -> confirmed stock history entry & reload persistence -> logged out.
4. `p7_staff_two` logged in -> confirmed scoped strictly to Bank Two (`O+ = 0`, Bank One absent) -> logged out.
5. Public search (`O+`, `10 km`, `Pune`) -> returned Bank One (`0.3 km away`, `18 units`), rendered synchronized Leaflet map & marker popup, `tel:112` emergency links, and disclaimer; excluded zero-stock Bank Two.
6. Admin deactivated Bank One via confirmation modal -> re-running search displayed the empty-results state (`0 matching blood banks`).
7. Checked `/non-existent-route` -> rendered `404 Not Found` page.
8. Backend logs confirmed `200`/`201` responses on `/auth/login`, `/auth/refresh`, `/auth/me`, `/auth/logout`, `/staff/*`, `/admin/*`, `/blood-banks/search` with zero 500s or secret leakage.

### Responsive Viewport Checks (Zero Horizontal Overflow)
| Route | 375x812 (Mobile S) | 430x932 (Mobile L) | 768x1024 (Tablet) | 1366x768 (Laptop) | 1920x1080 (Desktop) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `/` (Landing) | Pass (`360px`) | Pass (`415px`) | Pass (`753px`) | Pass (`1351px`) | Pass (`1905px`) |
| `/search` (Results + Map) | Pass (`360px`) | Pass (`415px`) | Pass (`753px`) | Pass (`1351px`) | Pass (`1905px`) |
| `/staff/dashboard` | Pass (`360px`) | — | — | Pass (`1351px`) | — |
| `/admin/dashboard` | Pass (`360px`) | — | — | Pass (`1366px`) | — |

*(Verified `0` browser console errors and `0` unexpected failed network requests across all checked workflows.)*

---

## 5. Issues Discovered & Fixed in Phase 07

| Severity | Issue | Root Cause | Fix & Regression Test |
| :--- | :--- | :--- | :--- |
| **Medium** | Punctuation-only phone strings (e.g., `"-------"`) passed validation; whitespace-padded short names trimmed after `min_length` check | `PHONE_PATTERN` checked allowed characters without minimum digit count; `strip_non_empty` ran in `after` mode | Added `>= 7` digit check + `mode="before"` strip validator in `backend/app/schemas/blood_bank.py` and digit check in `BloodBankFormPage.tsx`; verified in Pytest & Vitest |
| **Medium** | Login rate-limit key bypassed by username casing/whitespace variations | Rate-limit key used raw `payload.username` instead of normalized `strip().lower()` | Normalized `rate_key` in `backend/app/api/v1/routes/auth.py`; added Pytest regression `test_rate_limit_normalizes_username_and_cors_security_headers_hold` |
| **Low** | Response timing gap on unknown usernames in `AuthService.login()` | Argon2id verification skipped when `user is None` | Added dummy Argon2id `verify_password` execution on missing users in `auth_service.py`; added unit regression check |
| **Low** | Missing `directions_url` URI-scheme guard; non-numeric `:id` sent to `/admin/blood-banks/NaN`; whitespace-only staff password allowed client-side | Missing `https?://` check in `BloodBankCard.tsx`; missing `Number.isInteger` guard in `BloodBankFormPage.tsx`; missing `.trim()` check in `AdminStaffPage.tsx` | Added URI-scheme guard, `:id` integer check, and password trim check; added Vitest cases in `phase07SecurityAndEdgeCases.test.tsx` |
| **Low** | `backend/README.md` status header still referenced Phase 04 | Missed documentation sync | Updated `backend/README.md` in Phase 07 |

---

## 6. Untested / Deferred Areas

- **Dedicated Standalone Playwright Suite & Postman Collection Export:** Live Chromium E2E checks ran via the interactive browser runner rather than a checked-in `playwright/` CI script or exported Postman JSON collection (Postman collection packaging/docs polish fits Phase 08/10 if desired).
- **Live Browser GPS Geolocation Prompt:** Browser geolocation permission-granted path in live hardware GPS was not exercised (covered via `useGeolocation` coordinates query parameter routing and Vitest/API GPS searches).
- **Production HTTPS Cookie Flag (`Secure=True`):** Local verification used HTTP (`APP_ENV=development`); HTTPS `COOKIE_SECURE=True` enforcement is verified by `Settings` unit tests and remains pending Phase 08/09 production server setup.
