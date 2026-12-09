# Data Flow Documentation — Blood Bank Finder

This document details the eight core system workflows across the Seeker, Blood Bank Staff, and Administrator roles.

---

## A. Public Blood Search (End-to-End Overview)

1. Seeker selects a blood group (`A+`..`O-`), radius (`5`, `10`, or `25` km; default `10`), and provides coordinates via GPS or a city/pincode query.
2. Frontend calls `GET /api/v1/blood-banks/search`.
3. Backend resolves `(lat, lng)` (either validating supplied coordinates or invoking the geocoding adapter).
4. Backend executes a bounding-box pre-filter on active `blood_banks` joined with `blood_stock` (`units_available > 0` for the selected group).
5. Backend calculates exact Haversine distance for each candidate, filters to `distance_km <= radius_km`, sorts ascending by distance, and computes `is_outdated` (`now_utc - stock_last_updated_at > 24h`) using server-side UTC timestamps.
6. Frontend renders the synchronized result list, interactive Leaflet map markers/popups, `"MAY BE OUTDATED"` badges where applicable, `tel:` call links, external directions links, and the mandatory disclaimer + `112` emergency banner.

```mermaid
sequenceDiagram
    actor Seeker
    participant UI as React Frontend + Leaflet
    participant API as FastAPI Search Route
    participant Svc as SearchService
    participant DB as PostgreSQL

    Seeker->>UI: Select blood group, radius, location
    UI->>API: GET /api/v1/blood-banks/search
    API->>Svc: Validate params & resolve coordinates
    Svc->>DB: Query active banks + stock > 0 (bounding box)
    DB-->>Svc: Candidate bank rows
    Svc->>Svc: Haversine filter, sort ascending, check 24h freshness
    Svc-->>API: SearchResponse + disclaimer + 112
    API-->>UI: 200 OK JSON
    UI-->>Seeker: Render cards, map markers, and disclaimer
```

---

## B. Search Using Browser GPS

1. Seeker clicks **"Use Current Location"**.
2. Browser prompts for geolocation permission via `navigator.geolocation.getCurrentPosition`.
3. **Success Path:** Coordinates `(latitude, longitude)` are captured transiently in component state and sent as `lat` & `lng` query parameters.
4. **Error Paths:**
   - Permission denied -> UI displays clear explanation and focuses the city/pincode input fallback.
   - Position unavailable / timeout -> UI informs the user and offers retry or manual entry.
5. Coordinates are never tracked continuously or persisted in the database.

```mermaid
flowchart TD
    Start["Seeker clicks Use Current Location"] --> GeoAPI{"Browser Geolocation Supported?"}
    GeoAPI -- No --> Fallback["Show message and focus City/Pincode input"]
    GeoAPI -- Yes --> Prompt["Request one-time position"]
    Prompt -- Permission Denied --> Denied["Show permission message and manual fallback"]
    Prompt -- Unavailable or Timeout --> Timeout["Show GPS error and retry/manual fallback"]
    Prompt -- Success --> CallAPI["Call GET /api/v1/blood-banks/search with lat and lng"]
    CallAPI --> Render["Plot search marker and matching banks on map"]
```

---

## C. Search Using City or Pincode

1. Seeker enters a city name (e.g., `"Pune"`) or pincode (e.g., `"411001"`) and submits.
2. Frontend validates non-empty input and calls `GET /api/v1/blood-banks/search?location=...`.
3. `SearchService` delegates to `GeocodingProvider.geocode(query)`:
   - Checks in-memory TTL cache first.
   - On cache miss, acquires rate-limit slot and queries the geocoding provider (e.g., Nominatim with `User-Agent` and `countrycodes=in`).
4. **Error & Ambiguity Handling:**
   - `0` matches -> `404 LOCATION_NOT_FOUND` -> UI asks user to verify city/pincode.
   - Ambiguous matches -> `400 AMBIGUOUS_LOCATION` with candidate labels -> UI lets user refine/pick.
   - Provider timeout / 5xx -> `503 GEOCODING_UNAVAILABLE` -> UI shows friendly retry / GPS option.
5. **Success:** Resolved `(latitude, longitude, display_name)` feeds directly into Haversine search and is echoed in `resolved_location` so the UI and Leaflet map display the searched origin accurately.

```mermaid
sequenceDiagram
    actor Seeker
    participant UI as React Frontend
    participant API as FastAPI Search Route
    participant Cache as Geocode TTL Cache
    participant Geo as Geocoding Provider

    Seeker->>UI: Enter city or pincode
    UI->>API: GET /api/v1/blood-banks/search?location=411001
    API->>Cache: Lookup normalized query
    alt Cache Hit
        Cache-->>API: Cached (lat, lng, display_name)
    else Cache Miss
        API->>Geo: Rate-limited geocode request
        alt Valid Result
            Geo-->>API: Coordinates + display_name
            API->>Cache: Store in TTL cache
        else Not Found
            Geo-->>API: Empty result
            API-->>UI: 404 LOCATION_NOT_FOUND
        else Timeout / Error
            Geo-->>API: Network/5xx error
            API-->>UI: 503 GEOCODING_UNAVAILABLE
        end
    end
```

---

## D. Staff Login

1. Staff user navigates to `/login` and submits `username` + `password`.
2. Frontend sends `POST /api/v1/auth/login` with `withCredentials: true`.
3. Rate limiter checks IP/username attempt budget.
4. `AuthService` looks up user by `username`, verifies `password` against `password_hash` via Argon2id, and checks `user.is_active == True`.
5. On success, backend generates `access_token` (15m), `refresh_token` (7d), and `csrf_token`, sets cookies (`HttpOnly` for JWTs), and returns sanitized user profile (`id`, `username`, `role`, `blood_bank_id`, `blood_bank_name`).
6. Frontend `AuthContext` stores user metadata in memory and redirects Staff to `/staff/dashboard` (or Admin to `/admin/dashboard`).

```mermaid
sequenceDiagram
    actor Staff
    participant UI as React Login Page
    participant API as POST /api/v1/auth/login
    participant Auth as AuthService
    participant DB as PostgreSQL

    Staff->>UI: Submit username and password
    UI->>API: POST /api/v1/auth/login
    API->>Auth: Check rate limit and verify credentials
    Auth->>DB: SELECT user WHERE username = :u
    DB-->>Auth: User record (password_hash, role, is_active)
    Auth->>Auth: Argon2id verify + check is_active
    alt Valid & Active
        Auth-->>API: Issue JWTs + CSRF token
        API-->>UI: 200 OK + Set-Cookie (HttpOnly JWTs, csrf_token)
        UI-->>Staff: Redirect to Staff Dashboard
    else Invalid Credentials
        API-->>UI: 401 Unauthorized
    else Inactive Account
        API-->>UI: 403 ACCOUNT_INACTIVE
    end
```

---

## E. Staff Stock Update

1. Staff opens Staff Dashboard; frontend loads `GET /api/v1/staff/blood-stock` (showing their assigned bank and all 8 blood groups).
2. Staff edits unit counts (validated client-side as non-negative integers) and clicks **Save**.
3. Axios sends `PUT /api/v1/staff/blood-stock` with `HttpOnly` cookie and `X-CSRF-Token` header — **without any `blood_bank_id` in the payload**.
4. Backend `require_staff` verifies JWT, `is_active`, `role == "staff"`, and CSRF token, and extracts `blood_bank_id` from the authenticated user's DB record.
5. `StockService` runs a single PostgreSQL transaction:
   - Locks the 8 `blood_stock` rows (`SELECT ... FOR UPDATE`).
   - Captures `old_values`, validates all 8 `new_values` (`>= 0`).
   - Updates `blood_stock` rows + timestamps.
   - Updates `blood_banks.stock_last_updated_at = NOW()`.
   - Inserts audit record into `stock_update_logs`.
6. Commits transaction and returns updated stock + new timestamp; UI displays confirmation banner and latest timestamp.

```mermaid
sequenceDiagram
    actor Staff
    participant UI as Staff Dashboard
    participant API as PUT /api/v1/staff/blood-stock
    participant Deps as Auth & CSRF Deps
    participant Svc as StockService
    participant DB as PostgreSQL

    Staff->>UI: Edit 8 stock counts and click Save
    UI->>API: PUT /api/v1/staff/blood-stock (Cookie + X-CSRF-Token)
    API->>Deps: Verify JWT, active staff role, CSRF, derive blood_bank_id
    Deps-->>API: Authenticated Staff (bank_id from DB)
    API->>Svc: update_bank_stock(bank_id, user_id, payload)
    Svc->>DB: BEGIN TRANSACTION
    Svc->>DB: SELECT blood_stock FOR UPDATE WHERE blood_bank_id = bank_id
    Svc->>DB: UPDATE blood_stock, UPDATE blood_banks.stock_last_updated_at
    Svc->>DB: INSERT INTO stock_update_logs (old_values, new_values)
    Svc->>DB: COMMIT
    DB-->>Svc: Success
    Svc-->>API: Updated stocks + stock_last_updated_at
    API-->>UI: 200 OK
    UI-->>Staff: Show confirmation & updated timestamp
```

---

## F. Admin Creates Blood Bank

1. Authenticated Administrator submits the "Add Blood Bank" form (name, address, phone, latitude, longitude).
2. Frontend sends `POST /api/v1/admin/blood-banks` with cookie + `X-CSRF-Token`.
3. `require_admin` verifies Admin role and active status; Pydantic validates non-empty fields and coordinate ranges (`lat in [-90, 90]`, `lng in [-180, 180]`).
4. Inside a single transaction, `AdminService` inserts the `blood_banks` row (`is_active = True`, `stock_last_updated_at = NULL`) and creates all 8 `blood_stock` rows (`units_available = 0`).
5. Commits and returns `201 Created`; Admin dashboard refreshes bank list.

```mermaid
flowchart LR
    A["Admin submits bank form"] --> B["require_admin + CSRF + Pydantic check"]
    B --> C["BEGIN DB Transaction"]
    C --> D["INSERT blood_banks row"]
    D --> E["INSERT 8 blood_stock rows (0 units each)"]
    E --> F["COMMIT and return 201 Created"]
```

---

## G. Admin Creates Staff Account

1. Authenticated Administrator opens "Create Staff Account", enters `username`, initial `password`, and selects an existing `blood_bank_id`.
2. Frontend sends `POST /api/v1/admin/staff` with cookie + `X-CSRF-Token`.
3. `require_admin` verifies Admin permissions.
4. `AdminService` checks:
   - Target `blood_bank_id` exists in `blood_banks` (`404` if not).
   - `username` is not already taken (`409` if duplicate).
5. Backend hashes password using Argon2id and inserts `users` row with `role = "staff"`, `blood_bank_id`, and `is_active = True`.
6. Returns `201 Created` with sanitized staff DTO (excluding `password_hash`).

```mermaid
sequenceDiagram
    actor Admin
    participant UI as Admin Dashboard
    participant API as POST /api/v1/admin/staff
    participant Svc as AdminService
    participant DB as PostgreSQL

    Admin->>UI: Submit username, password, assigned bank
    UI->>API: POST /api/v1/admin/staff
    API->>Svc: Verify admin role & validate input
    Svc->>DB: Verify blood_bank_id exists & username unique
    Svc->>Svc: Hash password with Argon2id
    Svc->>DB: INSERT INTO users (role='staff', blood_bank_id)
    DB-->>Svc: Created staff user
    Svc-->>API: Sanitized StaffResponse (no password_hash)
    API-->>UI: 201 Created
```

---

## H. Admin Deactivates a Blood Bank

1. Authenticated Administrator clicks **Deactivate** on an active blood bank and confirms the action.
2. Frontend sends `PATCH /api/v1/admin/blood-banks/{id}/deactivate` with cookie + `X-CSRF-Token`.
3. `require_admin` validates Admin role.
4. `AdminService` updates `blood_banks.is_active = False` and `updated_at = NOW()`.
5. Existing `blood_stock` and `stock_update_logs` remain intact for auditability, while all subsequent `GET /api/v1/blood-banks/search` queries exclude this bank via `WHERE blood_banks.is_active = TRUE`.

```mermaid
flowchart TD
    Admin["Admin confirms bank deactivation"] --> Req["PATCH /api/v1/admin/blood-banks/{id}/deactivate"]
    Req --> Auth["require_admin + CSRF check"]
    Auth --> Update["UPDATE blood_banks SET is_active = FALSE"]
    Update --> Effect1["Bank retained in Admin list & audit logs"]
    Update --> Effect2["Bank immediately excluded from Public Search"]
```
