# API Documentation — Blood Bank Finder (`/api/v1/`)

> **Status:** Phase 06 Complete — React Frontend Integrated with FastAPI Backend, PostgreSQL Persistence, Hybrid JWT Auth, Single-Flight Refresh, and CSRF Protection.

## 1. Global API Conventions

- **Base Path:** `/api/v1`
- **Content Type:** `application/json` (UTF-8)
- **Timestamps:** ISO-8601 UTC strings (e.g., `"2026-12-09T17:15:00Z"`).
- **Supported Blood Groups:** `"A+"`, `"A-"`, `"B+"`, `"B-"`, `"AB+"`, `"AB-"`, `"O+"`, `"O-"`
- **Authentication Mechanism:**
  - Protected endpoints (`/auth/me`, `/staff/*`, `/admin/*`) authenticate via `Authorization: Bearer <access_token>` (15-minute JWT held in frontend memory).
  - Refresh & logout (`/auth/refresh`, `/auth/logout`) authenticate via `HttpOnly` `refresh_token` cookie (7-day JWT backed by `auth_sessions`) and require the `X-CSRF-Token` header matching the `csrf_token` cookie.
- **Standard Error Envelope:**

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable explanation of the error.",
    "details": []
  }
}
```

---

## 2. Public Endpoints (No Authentication Required)

### 2.1 Health Check *(Implemented — Phase 03/04, Public)*
`GET /api/v1/health`

- **Purpose:** Verify API availability and live database connectivity (`SELECT 1` when `REPOSITORY_BACKEND=postgresql`) without exposing secrets or connection strings.
- **Auth:** Public.
- **Parameters:** None.
- **Success Response (`200 OK`):**
```json
{
  "status": "ok",
  "service": "Blood Bank Finder API",
  "version": "1.0.0",
  "environment": "development",
  "repository": "postgresql",
  "database": "connected",
  "timestamp": "2026-12-09T18:20:00Z"
}
```
- **Error Responses:**
  - `503 Service Unavailable`: Database unreachable (`status: "degraded"`, `database: "disconnected"`).

---

### 2.2 Public Blood Bank Search *(Implemented — Phase 03, Public)*
`GET /api/v1/blood-banks/search`

- **Purpose:** Locate active blood banks within a chosen radius that have positive stock (`units_available > 0`) for the requested blood group, sorted by nearest Haversine distance.
- **Auth:** Public.
- **Query Parameters:**
  - `blood_group` (required, string): One of `A+`, `A-`, `B+`, `B-`, `AB+`, `AB-`, `O+`, `O-`.
  - `radius_km` (optional, integer, default `10`): Must be `5`, `10`, or `25`.
  - **Location input (mutually exclusive — provide either `latitude`+`longitude` OR `location`):**
    - `latitude` (optional, float): Latitude in `[-90, 90]`. Must be paired with `longitude`.
    - `longitude` (optional, float): Longitude in `[-180, 180]`. Must be paired with `latitude`.
    - `location` (optional, string, 2–120 chars): City name or pincode (e.g., `"Pune"` or `"411001"`).
- **Success Response (`200 OK`):**
```json
{
  "search_origin": {
    "source": "geocoded",
    "query": "411001",
    "display_name": "Pune, Maharashtra, 411001, India",
    "latitude": 18.5204,
    "longitude": 73.8567
  },
  "selected_blood_group": "O+",
  "radius_km": 10,
  "result_count": 1,
  "disclaimer": "Blood availability is subject to change. Please contact the blood bank directly to confirm stock availability before travelling.",
  "emergency_number": "112",
  "results": [
    {
      "bank_id": 1,
      "bank_name": "Civic Care Central Blood Bank (Demo)",
      "address": "14 Health Avenue, Shivajinagar, Pune, Maharashtra 411005",
      "phone": "+91-20-5550101",
      "latitude": 18.5308,
      "longitude": 73.8475,
      "blood_group": "O+",
      "units_available": 22,
      "distance_km": 1.51,
      "stock_updated_at": "2026-12-09T15:00:00Z",
      "is_outdated": false,
      "directions_url": "https://www.openstreetmap.org/directions?from=18.52040,73.85670&to=18.53080,73.84750"
    }
  ]
}
```
> **Freshness Rule:** Computed strictly server-side from the **selected blood group's own `stock.updated_at`** timestamp. If `stock_updated_at` is `null`, older than 24 hours relative to server UTC time, or an invalid future timestamp beyond clock-skew tolerance, `is_outdated` is `true`.
- **Error Responses:**
  - `400 Bad Request`: Ambiguous location (`AMBIGUOUS_LOCATION`), invalid radius (`INVALID_RADIUS`), or missing/incomplete/conflicting location parameters.
  - `404 Not Found`: City or pincode could not be geocoded (`LOCATION_NOT_FOUND`).
  - `422 Unprocessable Entity`: Invalid `blood_group`, out-of-range coordinates, or query string < 2 characters (`VALIDATION_ERROR`).
  - `503 Service Unavailable`: External geocoding provider timed out, rate-limited, or failed (`GEOCODING_UNAVAILABLE`).

---

## 3. Authentication Endpoints *(Implemented — Phase 05)*

### 3.1 Login
`POST /api/v1/auth/login`

- **Purpose:** Authenticate an active Staff or Admin user, verify password with Argon2id, create a database refresh session in `auth_sessions`, return a short-lived Bearer access token, and set `HttpOnly` `refresh_token` + `csrf_token` cookies.
- **Auth:** Public (Sliding-window rate-limited: `LOGIN_RATE_LIMIT_MAX_ATTEMPTS` per `LOGIN_RATE_LIMIT_WINDOW_SECONDS`).
- **Request Body:**
```json
{
  "username": "staff_pune_01",
  "password": "StrongPassword!123"
}
```
- **Success Response (`200 OK`):**
  - Sets cookies: `refresh_token` (`HttpOnly`, `Path=/api/v1/auth`), `csrf_token` (`Path=/`).
```json
{
  "access_token": "<short-lived-jwt>",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": 12,
    "username": "staff_pune_01",
    "role": "staff",
    "blood_bank_id": 3,
    "blood_bank_name": "Sahyadri Blood Centre",
    "is_active": true
  }
}
```
- **Error Responses:**
  - `401 Unauthorized`: Generic `"Invalid username or password."` (`INVALID_CREDENTIALS`) — never reveals whether username or password failed.
  - `403 Forbidden`: Account is deactivated (`ACCOUNT_INACTIVE`).
  - `422 Unprocessable Entity`: Missing or malformed credentials.
  - `429 Too Many Requests`: Login rate limit exceeded (`RATE_LIMIT_EXCEEDED`).

---

### 3.2 Refresh Access Token
`POST /api/v1/auth/refresh`

- **Purpose:** Atomically rotate the database refresh session, detect refresh token reuse (revoking the entire family on replay), issue a fresh Bearer `access_token`, and set rotated `refresh_token` + `csrf_token` cookies.
- **Auth:** `refresh_token` HttpOnly cookie + `X-CSRF-Token` header.
- **Request Body:** None.
- **Success Response (`200 OK`):**
```json
{
  "access_token": "<new-short-lived-jwt>",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": 12,
    "username": "staff_pune_01",
    "role": "staff",
    "blood_bank_id": 3,
    "blood_bank_name": "Sahyadri Blood Centre",
    "is_active": true
  }
}
```
- **Error Responses:**
  - `401 Unauthorized`: Missing, expired, revoked, or reused refresh token (`REFRESH_TOKEN_REUSED` / `REFRESH_SESSION_INVALID`).
  - `403 Forbidden`: CSRF mismatch (`CSRF_VALIDATION_FAILED`) or inactive account (`ACCOUNT_INACTIVE`).

---

### 3.3 Logout
`POST /api/v1/auth/logout`

- **Purpose:** Revoke the current refresh session in PostgreSQL and clear `refresh_token` and `csrf_token` cookies.
- **Auth:** `X-CSRF-Token` matching `csrf_token` cookie.
- **Request Body:** None.
- **Success Response (`200 OK`):**
```json
{
  "message": "Logged out successfully."
}
```
- **Error Responses:**
  - `403 Forbidden`: CSRF validation failure (`CSRF_VALIDATION_FAILED`).

---

### 3.4 Current User Profile
`GET /api/v1/auth/me`

- **Purpose:** Return sanitized profile metadata for the authenticated staff or admin user.
- **Auth:** `Authorization: Bearer <access_token>` (`admin` or `staff`).
- **Success Response (`200 OK`):**
```json
{
  "id": 12,
  "username": "staff_pune_01",
  "role": "staff",
  "blood_bank_id": 3,
  "blood_bank_name": "Sahyadri Blood Centre",
  "is_active": true
}
```
- **Error Responses:**
  - `401 Unauthorized`: Missing, invalid, or expired Bearer token.
  - `403 Forbidden`: User account is inactive (`ACCOUNT_INACTIVE`).

---

## 4. Staff Endpoints (Role: `staff` — *Implemented & Protected*)

> **Security Invariant:** Requires `Authorization: Bearer <access_token>` for an active `staff` user. No staff endpoint accepts a `blood_bank_id` from the client; all queries and updates are scoped strictly to `current_user.blood_bank_id`.

### 4.1 Get Assigned Bank Stock
`GET /api/v1/staff/blood-stock`

- **Purpose:** Retrieve the assigned blood bank's details, latest stock update timestamp, and all 8 blood group quantities.
- **Auth:** `require_staff` (`Authorization: Bearer <access_token>`).
- **Success Response (`200 OK`):**
```json
{
  "blood_bank": {
    "id": 3,
    "name": "Sahyadri Blood Centre",
    "address": "123 FC Road, Shivajinagar, Pune, Maharashtra 411004",
    "phone": "+91-20-12345678",
    "is_active": true,
    "stock_last_updated_at": "2026-12-09T14:00:00Z"
  },
  "stocks": [
    { "blood_group": "A+", "units_available": 10, "updated_at": "2026-12-09T14:00:00Z" },
    { "blood_group": "A-", "units_available": 2, "updated_at": "2026-12-09T14:00:00Z" },
    { "blood_group": "B+", "units_available": 8, "updated_at": "2026-12-09T14:00:00Z" },
    { "blood_group": "B-", "units_available": 0, "updated_at": "2026-12-09T14:00:00Z" },
    { "blood_group": "AB+", "units_available": 4, "updated_at": "2026-12-09T14:00:00Z" },
    { "blood_group": "AB-", "units_available": 1, "updated_at": "2026-12-09T14:00:00Z" },
    { "blood_group": "O+", "units_available": 14, "updated_at": "2026-12-09T14:00:00Z" },
    { "blood_group": "O-", "units_available": 3, "updated_at": "2026-12-09T14:00:00Z" }
  ]
}
```
- **Error Responses:**
  - `401 Unauthorized`: Not authenticated.
  - `403 Forbidden`: User is not `staff` or is inactive.

---

### 4.2 Update Assigned Bank Stock
`PUT /api/v1/staff/blood-stock`

- **Purpose:** Transactionally update unit counts for all 8 blood groups of the authenticated staff member's assigned bank, update `stock_last_updated_at`, and append an audit log.
- **Auth:** `require_staff` + `X-CSRF-Token`.
- **Request Body:** Must contain all 8 blood groups (or validated map of all 8 groups) with non-negative integers.
```json
{
  "stocks": [
    { "blood_group": "A+", "units_available": 12 },
    { "blood_group": "A-", "units_available": 2 },
    { "blood_group": "B+", "units_available": 8 },
    { "blood_group": "B-", "units_available": 1 },
    { "blood_group": "AB+", "units_available": 4 },
    { "blood_group": "AB-", "units_available": 1 },
    { "blood_group": "O+", "units_available": 15 },
    { "blood_group": "O-", "units_available": 3 }
  ]
}
```
- **Success Response (`200 OK`):**
```json
{
  "message": "Stock updated successfully.",
  "blood_bank_id": 3,
  "stock_last_updated_at": "2026-12-09T17:20:00Z",
  "stocks": [
    { "blood_group": "A+", "units_available": 12, "updated_at": "2026-12-09T17:20:00Z" }
  ]
}
```
- **Error Responses:**
  - `401 Unauthorized`: Not authenticated.
  - `403 Forbidden`: Not `staff`, inactive user, or CSRF failure.
  - `422 Unprocessable Entity`: Negative unit value, duplicate blood group in payload, or missing any of the 8 blood groups.

---

### 4.3 Get Assigned Bank Stock Update History
`GET /api/v1/staff/stock-history`

- **Purpose:** View recent audit logs for the staff member's assigned blood bank.
- **Auth:** `require_staff`.
- **Query Parameters:** `limit` (optional, default `20`, max `100`), `offset` (optional, default `0`).
- **Success Response (`200 OK`):**
```json
{
  "total": 1,
  "items": [
    {
      "id": 45,
      "blood_bank_id": 3,
      "updated_by_user_id": 12,
      "updated_by_username": "staff_pune_01",
      "old_values": { "A+": 10, "A-": 2, "B+": 8, "B-": 0, "AB+": 4, "AB-": 1, "O+": 14, "O-": 3 },
      "new_values": { "A+": 12, "A-": 2, "B+": 8, "B-": 1, "AB+": 4, "AB-": 1, "O+": 15, "O-": 3 },
      "updated_at": "2026-12-09T17:20:00Z"
    }
  ]
}
```
- **Error Responses:**
  - `401 Unauthorized` / `403 Forbidden`.

---

## 5. Admin Endpoints (Role: `admin` — *Implemented & Protected*)

> **Security Invariant:** Requires `Authorization: Bearer <access_token>` for an active `admin` user. Staff and unauthenticated callers receive `403` / `401`.

### 5.1 Create Blood Bank
`POST /api/v1/admin/blood-banks`

- **Purpose:** Register a new blood bank and atomically initialize its 8 `blood_stock` records with `0` units.
- **Auth:** `require_admin` + `X-CSRF-Token`.
- **Request Body:**
```json
{
  "name": "Deenanath Blood Bank",
  "address": "Erandwane, Pune, Maharashtra 411004",
  "phone": "+91-20-66023000",
  "latitude": 18.5021,
  "longitude": 73.8331
}
```
- **Success Response (`201 Created`):**
```json
{
  "id": 4,
  "name": "Deenanath Blood Bank",
  "address": "Erandwane, Pune, Maharashtra 411004",
  "phone": "+91-20-66023000",
  "latitude": 18.5021,
  "longitude": 73.8331,
  "is_active": true,
  "stock_last_updated_at": null,
  "created_at": "2026-12-09T17:22:00Z",
  "updated_at": "2026-12-09T17:22:00Z"
}
```
- **Error Responses:** `401`, `403`, `422` (invalid coordinates or fields).

---

### 5.2 List All Blood Banks
`GET /api/v1/admin/blood-banks`

- **Purpose:** View all registered blood banks (both active and inactive).
- **Auth:** `require_admin`.
- **Query Parameters:** `is_active` (optional boolean filter), `search` (optional name/city filter), `limit` (default `50`), `offset` (default `0`).
- **Success Response (`200 OK`):**
```json
{
  "total": 1,
  "items": [
    {
      "id": 4,
      "name": "Deenanath Blood Bank",
      "address": "Erandwane, Pune, Maharashtra 411004",
      "phone": "+91-20-66023000",
      "latitude": 18.5021,
      "longitude": 73.8331,
      "is_active": true,
      "stock_last_updated_at": null,
      "created_at": "2026-12-09T17:22:00Z",
      "updated_at": "2026-12-09T17:22:00Z"
    }
  ]
}
```
- **Error Responses:** `401`, `403`.

---

### 5.3 Get Single Blood Bank
`GET /api/v1/admin/blood-banks/{id}`

- **Purpose:** Retrieve full details (and optionally current stock summary/staff count) of a specific blood bank.
- **Auth:** `require_admin`.
- **Path Parameters:** `id` (integer, blood bank ID).
- **Success Response (`200 OK`):** Same blood bank object plus `stocks` summary.
- **Error Responses:** `401`, `403`, `404 Not Found`.

---

### 5.4 Update Blood Bank Details
`PUT /api/v1/admin/blood-banks/{id}`

- **Purpose:** Edit a blood bank's name, address, phone, coordinates, or active flag.
- **Auth:** `require_admin` + `X-CSRF-Token`.
- **Path Parameters:** `id` (integer).
- **Request Body:**
```json
{
  "name": "Deenanath Mangeshkar Blood Bank",
  "address": "Erandwane, Pune, Maharashtra 411004",
  "phone": "+91-20-66023001",
  "latitude": 18.5021,
  "longitude": 73.8331,
  "is_active": true
}
```
- **Success Response (`200 OK`):** Updated blood bank object.
- **Error Responses:** `401`, `403`, `404 Not Found`, `422 Unprocessable Entity`.

---

### 5.5 Deactivate Blood Bank
`PATCH /api/v1/admin/blood-banks/{id}/deactivate`

- **Purpose:** Soft-deactivate a blood bank (`is_active = false`) so it is immediately excluded from public search while preserving stock and audit records.
- **Auth:** `require_admin` + `X-CSRF-Token`.
- **Path Parameters:** `id` (integer).
- **Request Body:** None.
- **Success Response (`200 OK`):**
```json
{
  "id": 4,
  "is_active": false,
  "message": "Blood bank deactivated successfully."
}
```
- **Error Responses:** `401`, `403`, `404 Not Found`.

---

### 5.6 Create Staff Account
`POST /api/v1/admin/staff`

- **Purpose:** Create a new staff user assigned to an existing blood bank (no public staff registration exists).
- **Auth:** `require_admin` + `X-CSRF-Token`.
- **Request Body:**
```json
{
  "username": "staff_deenanath_01",
  "password": "InitialStrongPassword!99",
  "blood_bank_id": 4
}
```
- **Success Response (`201 Created`):** *(Never returns `password_hash`)*
```json
{
  "id": 15,
  "username": "staff_deenanath_01",
  "role": "staff",
  "blood_bank_id": 4,
  "blood_bank_name": "Deenanath Blood Bank",
  "is_active": true,
  "created_at": "2026-12-09T17:25:00Z"
}
```
- **Error Responses:**
  - `401`, `403`.
  - `404 Not Found`: Specified `blood_bank_id` does not exist.
  - `409 Conflict`: `username` already exists.
  - `422 Unprocessable Entity`: Weak password or invalid username format.

---

### 5.7 List Staff Accounts
`GET /api/v1/admin/staff`

- **Purpose:** View all staff accounts and their assigned blood banks and active status.
- **Auth:** `require_admin`.
- **Query Parameters:** `blood_bank_id` (optional integer), `is_active` (optional boolean), `limit` (default `50`), `offset` (default `0`).
- **Success Response (`200 OK`):**
```json
{
  "total": 1,
  "items": [
    {
      "id": 15,
      "username": "staff_deenanath_01",
      "role": "staff",
      "blood_bank_id": 4,
      "blood_bank_name": "Deenanath Blood Bank",
      "is_active": true,
      "created_at": "2026-12-09T17:25:00Z"
    }
  ]
}
```
- **Error Responses:** `401`, `403`.

---

## 6. Proposed Contract Refinements (Phase 01 Review)

1. **Staff Access Management Endpoint (`PATCH /api/v1/admin/staff/{id}`):**
   - *Reason:* `PROJECT_CONTEXT.md` specifies that Administrators must **"Manage staff access"**. The initial endpoint list includes `POST /admin/staff` and `GET /admin/staff`, which creates and lists staff but lacks an endpoint to deactivate/reactivate a staff user (`is_active`) or reassign their `blood_bank_id`. Adding `PATCH /api/v1/admin/staff/{id}` (accepting `{ is_active?, blood_bank_id? }`) closes this functional gap cleanly.
2. **Bank Reactivation (`PATCH /api/v1/admin/blood-banks/{id}/activate` or `is_active` via `PUT`):**
   - *Reason:* While `/deactivate` provides an explicit, auditable deactivation action, keeping `is_active` editable on `PUT /api/v1/admin/blood-banks/{id}` (or offering `/activate`) lets an administrator restore a temporarily deactivated bank without database manual intervention.
3. **Explicit `resolved_location` Object in Search Response:**
   - *Reason:* When searching by city or pincode, returning `{ display_name, latitude, longitude }` allows the frontend to place the search origin marker accurately on the Leaflet map and clearly inform the user what place was resolved.
4. **Strict All-8-Groups Payload on `PUT /api/v1/staff/blood-stock`:**
   - *Reason:* Using `PUT` semantics with all 8 blood groups guarantees the staff UI and backend remain synchronized on the complete inventory snapshot, preventing accidental partial/stale group omissions and simplifying atomic `old_values` vs `new_values` audit logging.

---

## 7. Frontend Compatibility & Phase 06 Integration Resolution

All Phase 03 vs Phase 02 contract differences were reconciled in **Phase 06 (Frontend/Backend Integration)** via the dedicated `frontend/src/services/api/` adapters and `frontend/src/services/apiClient.ts`:

| Area | Frontend Expected Field / Shape | Backend Field / Shape | Phase 06 Resolution Implemented |
| :--- | :--- | :--- | :--- |
| Search Query GPS Params | `lat`, `lng` | `latitude`, `longitude` | `apiSearchService` maps `{ lat, lng }` to `{ latitude, longitude }` on `GET /blood-banks/search`. |
| Search Response Top-Level | `blood_group`, `total_results`, `resolved_location` | `selected_blood_group`, `result_count`, `search_origin` | `apiSearchService` maps backend response keys into `SearchBloodBanksResponse`. |
| Search Result Item | `id`, `name`, `stock_last_updated_at`, `freshness_status`, `outdated_warning` | `bank_id`, `bank_name`, `stock_updated_at`, `is_outdated` | `apiSearchService` maps fields cleanly and derives `freshness_status` / `"MAY BE OUTDATED"` from server `is_outdated`. |
| Admin Bank Deactivation | `deactivateBloodBank(id) -> BloodBank` | `PATCH /admin/blood-banks/{id}/deactivate` returns `BloodBankDeactivateResponse` | `apiAdminService.deactivateBloodBank(id)` executes `PATCH .../deactivate` then `GET /admin/blood-banks/{id}` to return the updated `BloodBank`. |
| Staff Isolation | `IStaffService` zero-bank-ID signatures | `GET/PUT /staff/blood-stock`, `GET /staff/stock-history` | Removed frontend `blood_bank_id` arguments from `IStaffService` and `StaffDashboardPage`; backend resolves bank exclusively from the authenticated user. |
| Auth Login & Refresh | In-memory access JWT + `HttpOnly` refresh cookie + reload restore | `POST /auth/login`, `/refresh`, `/logout`, `GET /auth/me` | `tokenStore.ts` holds access JWT in memory only; `apiClient.ts` attaches `Authorization: Bearer` & `X-CSRF-Token`, coalesces concurrent `401`s onto single-flight `/auth/refresh`, and `AuthContext` calls `restoreSession()` on mount. |
