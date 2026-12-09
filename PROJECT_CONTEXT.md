# PROJECT_CONTEXT.md — Blood Bank Finder

## 1. Project Overview

- **Project Name:** Blood Bank Finder
- **Project Type:** Full-stack web application (Third-year university project)
- **Purpose:** Enable people in need of blood to locate nearby blood banks with available stock for a specific blood group, view stock quantities and freshness, see bank locations on an interactive map, call blood banks directly, and get driving/navigation directions. Blood bank staff can securely update stock exclusively for their assigned bank, and administrators manage registered blood banks and staff accounts.
- **Core Priorities:** Real functionality, understandable modular architecture, reliability, security, usability, and ease of explanation during a viva.

---

## 2. Technology Stack

Unless a documented technical limitation requires a change, the project uses:

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React, Vite, TypeScript, Tailwind CSS, React Router, Axios (or equivalent API client), Leaflet with React-Leaflet |
| **Backend** | Python, FastAPI, Pydantic, SQLAlchemy |
| **Database** | PostgreSQL, Alembic (database migrations) |
| **Authentication & Security** | JWT-based authentication, Argon2 password hashing (or equivalent secure alternative), Role-Based Access Control (RBAC) |
| **Maps & Geolocation** | Leaflet, OpenStreetMap tiles, compliant geocoding provider (city/pincode lookup), Haversine distance calculation (or equivalent geographical formula) |
| **Testing** | Pytest (backend), Vitest (frontend), Playwright (critical E2E flows where appropriate), Postman (API verification) |
| **Version Control** | Git, GitHub |

---

## 3. User Roles & Permissions

There are **exactly three** application roles:

### A. Seeker (Public / Unauthenticated)
- No login required.
- Select required blood group (from the 8 supported groups).
- Choose search radius: `5 km`, `10 km` (default), or `25 km`.
- Search using browser geolocation (current location) or manually entered city/pincode.
- View nearby active blood banks with non-zero available stock, sorted by nearest distance.
- View stock quantity, full address, phone number, last stock update timestamp, and stock freshness status.
- View matching banks and search origin on an interactive Leaflet/OpenStreetMap map synchronized with the result list.
- Call the blood bank (`tel:` link) and open external map directions.

### B. Blood Bank Staff (Authenticated)
- Must log in with username and password.
- Scoped strictly to **their single assigned blood bank** (resolved server-side from the authenticated user identity; never from a client-supplied bank ID).
- View all 8 blood groups for their assigned bank.
- Update unit counts (non-negative integers) and save changes transactionally.
- View when stock was last updated.
- **Strict isolation:** Must NEVER access or modify any other blood bank's data.

### C. Administrator (Authenticated)
- Secure admin login (no public registration for staff or admins).
- Add new blood banks.
- View all blood banks (active and inactive).
- Edit blood bank details (name, address, phone, latitude, longitude, active status).
- Deactivate blood banks (deactivated banks must not appear in public search).
- Create staff accounts, assign each staff user to a specific blood bank, and manage staff access (`is_active`).

---

## 4. Supported Blood Groups & Stock Rules

The system supports **eight** blood groups:

`A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-`

- Every registered blood bank must have **one stock record for each of the 8 blood groups**.
- `units_available` must be a **non-negative integer** (`>= 0`).
- Stock updates must be **transactional**.
- The bank-level `stock_last_updated_at` timestamp is updated **only after a successful stock submission**.
- Every stock update creates an audit entry in `stock_update_logs` recording the blood bank, responsible staff user, and timestamp.

---

## 5. Core Functional & Business Rules

### Public Search & Freshness
1. Resolve seeker location (browser coordinates or geocoded city/pincode) into geographical coordinates `(latitude, longitude)`.
2. Query **active** blood banks within the requested radius (`5 km`, `10 km`, or `25 km`) using real geographical distance (Haversine or equivalent) — never textual address comparison.
3. Filter to banks with `units_available > 0` for the selected blood group.
4. Sort results by nearest distance ascending.
5. Each result includes:
   - Blood bank name
   - Full address
   - Phone number
   - Distance from search location
   - Available units
   - Last stock update time
   - Stock freshness status
   - External directions link
6. **Staleness Warning:** Based on **server-side timestamps**, if stock has not been updated within the last **24 hours**, display `"MAY BE OUTDATED"`.

### Interactive Map
- Built with Leaflet and OpenStreetMap tiles, including proper attribution and respecting tile usage policies.
- Displays the search location marker and markers for every matching blood bank.
- Marker interactions and popups show relevant bank information and stay synchronized with the search result list.

### Public Disclaimer & Emergency Information
Prominent display on the public results interface:
- Disclaimer text: `"Blood availability is subject to change. Please contact the blood bank directly to confirm stock availability before travelling."`
- India's national emergency number: **`112`**

### Location & Data Accuracy
- No random/fake coordinates in production.
- Graceful handling of: GPS permission denied, GPS unavailable, invalid city/pincode, geocoding failure, empty results, and network failure.
- Do not continuously track the seeker's location or persist precise seeker coordinates without explicit justification and consent.
- Respect geocoding provider usage policies, rate limits, caching, and attribution requirements.

---

## 6. Architecture & Code Quality Standards

### Frontend (`frontend/`)
Separated cleanly into:
- `pages/`
- `components/`
- `layouts/`
- `routes/` (route definitions and role guards)
- `context/` (AuthContext / session state)
- `services/` (Axios client & API calls)
- `hooks/`
- `types/`
- `utils/`

### Backend (`backend/`)
Separated cleanly into:
- `api/v1/routes/` & `api/deps.py` (versioned REST routes under `/api/v1/` and auth/RBAC dependency boundaries)
- `schemas/` (Pydantic v2 DTOs)
- `models/` (Domain entities in Phase 03; SQLAlchemy ORM models added in Phase 04)
- `db/` (database configuration & session management — Phase 04)
- `repositories/` (Repository protocols & Phase 03 in-memory store; SQLAlchemy repositories added in Phase 04)
- `services/` (business logic, search, geocoding adapter, stock & admin services)
- `core/` (environment settings, constants, structured logging, centralized exceptions)
- `middleware/` (security headers in Phase 03; CSRF & rate limiting added in Phase 05)
- `utils/` (Haversine distance, timestamp freshness helpers)
- `alembic/` (database migrations — Phase 04)
- `tests/` (Pytest unit and integration suites)

### Database Design Principles
Normalized relational schema in PostgreSQL with Alembic migrations:
1. `users` (`id`, `username`, `password_hash`, `role`, `blood_bank_id`, `is_active`, `created_at`, `updated_at`)
2. `auth_sessions` (`id`, `user_id`, `family_id`, `token_jti`, `token_hash`, `created_at`, `expires_at`, `last_used_at`, `revoked_at`, `revoked_reason`)
3. `blood_banks` (`id`, `name`, `address`, `city`, `state`, `pincode`, `phone`, `latitude`, `longitude`, `is_active`, `stock_last_updated_at`, `created_at`, `updated_at`)
4. `blood_stock` (`id`, `blood_bank_id`, `blood_group`, `units_available`, `updated_at`)
5. `stock_update_logs` (`id`, `blood_bank_id`, `actor_user_id`, `old_values`, `new_values`, `created_at`)

Constraints enforced at DB and schema level:
- Unique usernames
- Unique `(blood_bank_id, blood_group)` pair per bank
- Valid blood group enum/check constraint
- Non-negative stock quantities (`units_available >= 0`)
- Valid geographical coordinate bounds (`latitude` in `[-90, 90]`, `longitude` in `[-180, 180]`)
- Role-to-bank consistency (`admin` has `NULL` bank; `staff` has non-`NULL` bank)
- Foreign keys with appropriate integrity rules

---

## 7. Security Requirements

- Argon2id password hashing (no plaintext passwords).
- Hybrid JWT authentication: short-lived access token (`15m`, held in frontend memory and sent via `Authorization: Bearer`) + longer-lived refresh token (`7d`, `HttpOnly` cookie backed by hashed `auth_sessions` with atomic rotation and reuse detection) + double-submit `X-CSRF-Token` protection on cookie-authenticated endpoints.
- Role-based authorization middleware/dependencies (`seeker` public, `staff`, `admin`) enforcing `is_active` checks.
- **Critical Authorization Rule:** Never trust a `blood_bank_id` supplied by the frontend for staff stock updates; the frontend passes no bank ID and the backend always derives it from the authenticated user's server-side record.
- **Runtime Mode:** Production and default development runs connect directly to the FastAPI backend (`VITE_API_BASE_URL`); mock services are retained solely for Vitest suites or explicit dev opt-in (`VITE_USE_MOCK_DATA=true`) with zero silent mock fallback on backend failure.
- Only administrators may create staff accounts or add/edit/deactivate blood banks.
- Parameterized SQLAlchemy ORM queries (SQL injection protection).
- Server-side input validation via Pydantic.
- Rate limiting on authentication endpoints (normalized by client IP + lowercased username) and uniform Argon2id timing mitigation on unknown usernames.
- Input validation (strict blood group, coordinate bounds, stripped bank names, >= 7 digit phone validation, and `http(s)://` URI scheme check on external directions links).
- Secure error handling (never leak password hashes, secrets, stack traces, or unnecessary personal data).
- Never commit `.env` files or secrets to Git.

---

## 8. UI / UX Direction

- Clean healthcare-oriented design: white and light neutral backgrounds, dark readable typography, red primary accent color, subtle shadows, rounded corners, consistent spacing, and clear visual hierarchy.
- Avoid excessive gradients, distracting animations, cluttered dashboards, and multi-color noise.
- Fully responsive across desktop, laptop, tablet, and mobile.
- Accessible: keyboard navigation, readable contrast, semantic markup, and clear error states.

---

## 9. Documentation Suite

All project documentation must remain synchronized with the implementation:
- `PROJECT_CONTEXT.md` — Master project context, architecture, roles, and business rules.
- `DEVELOPMENT_PLAN.md` — Phased roadmap, completion status, pending work, and known issues.
- `docs/ARCHITECTURE.md` — System, location, authentication, security, and folder architecture.
- `docs/FRONTEND_ARCHITECTURE.md` — Frontend component hierarchy, routing, design system, mock layer, and integration points.
- `docs/DATABASE_DESIGN.md` — Schema, ER diagram, relationships, indexes, and constraints.
- `docs/API_DOCUMENTATION.md` — `/api/v1/` endpoints, schemas, status codes, and auth requirements.
- `docs/DATA_FLOW.md` — End-to-end workflows and Mermaid sequence/flow diagrams.
- `docs/TESTING_REPORT.md` — Phase 07 automated, static, dependency, responsive, and live E2E test execution results.
- `docs/SECURITY_REVIEW.md` — Phase 07 application security audit, fixes applied, and remaining operational risks.
- `docs/INFRASTRUCTURE.md` — Zero-cost hosting architecture (Cloudflare Pages + Functions proxy, Render FastAPI, Neon PostgreSQL, GitHub Actions CI).
- `docs/PRODUCTION_SETUP.md` — Windows 11 / PowerShell setup instructions for Neon, Render, and Cloudflare Pages.
- `docs/BACKUP_AND_RESTORE.md` — Database backup/restore (`pg_dump`/`pg_restore`) and local presentation backup runbook.
- `TESTING.md` — Final test summary/evidence index (Phase 10 consolidation).
- `README.md` — Overview, prerequisites, setup, environment variables, and local dev commands.

---

## 10. Strict Development Governance

- Follow Phases **00 through 10** strictly in order; never proceed to the next phase without explicit user approval.
- Never build the entire application in one shot; work strictly within the active phase.
- Inspect existing files before modifying; preserve working code.
- Never use hardcoded credentials, fake production data, or silent error swallowing.
- Never report a phase complete if required verification/tests have not passed.
- Present a structured Phase Completion Report at the end of every phase.
