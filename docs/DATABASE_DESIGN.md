# Database Design — Blood Bank Finder

## 1. Design Principles

- **DBMS:** PostgreSQL (managed via SQLAlchemy ORM and Alembic migrations).
- **Normalization:** Third Normal Form (3NF) separating identity (`users`), facilities (`blood_banks`), inventory (`blood_stock`), and immutable change history (`stock_update_logs`).
- **Timestamps:** All timestamps stored in UTC (`TIMESTAMP WITH TIME ZONE` / `timestamptz`).
- **Invariants Enforced in Database:**
  - Every registered blood bank has **exactly eight** `blood_stock` rows (one per valid blood group).
  - No duplicate usernames or duplicate `(blood_bank_id, blood_group)` records.
  - Non-negative integer stock quantities.
  - Valid geographic coordinate ranges.
  - Strict role-to-bank ownership (`admin` has `NULL` bank; `staff` has non-`NULL` bank).

---

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    BLOOD_BANKS ||--o{ USERS : "employs staff"
    BLOOD_BANKS ||--|{ BLOOD_STOCK : "holds 8 stock records"
    BLOOD_BANKS ||--o{ STOCK_UPDATE_LOGS : "has update history"
    USERS ||--o{ STOCK_UPDATE_LOGS : "performs updates"

    USERS {
        integer id PK
        varchar username UK
        varchar password_hash
        varchar role
        integer blood_bank_id FK
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    BLOOD_BANKS {
        integer id PK
        varchar name
        text address
        varchar phone
        double_precision latitude
        double_precision longitude
        boolean is_active
        timestamptz stock_last_updated_at
        timestamptz created_at
        timestamptz updated_at
    }

    BLOOD_STOCK {
        integer id PK
        integer blood_bank_id FK
        varchar blood_group
        integer units_available
        timestamptz updated_at
    }

    STOCK_UPDATE_LOGS {
        integer id PK
        integer blood_bank_id FK
        integer user_id FK
        jsonb old_values
        jsonb new_values
        timestamptz updated_at
    }
```

---

## 3. Table Specifications

### 3.1 `users`
Stores authenticated Administrator and Blood Bank Staff accounts (Seekers are public and do not have user records).

| Column | Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | NO | `IDENTITY` | Primary Key (`pk_users`) |
| `username` | `VARCHAR(64)` | NO | — | Unique (`uq_users_username`), trimmed/lowercase normalized |
| `password_hash` | `VARCHAR(255)` | NO | — | Argon2id hash string |
| `role` | `VARCHAR(16)` | NO | — | Check: `role IN ('admin', 'staff')` |
| `blood_bank_id` | `INTEGER` | YES | `NULL` | FK -> `blood_banks.id` (`ON DELETE RESTRICT`) |
| `is_active` | `BOOLEAN` | NO | `TRUE` | Inactive users cannot log in or refresh tokens |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | Server-generated UTC timestamp |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Updated on account modifications |

**Check Constraints:**
- `ck_users_role`: `role IN ('admin', 'staff')`
- `ck_users_role_bank_consistency`:
  `(role = 'admin' AND blood_bank_id IS NULL) OR (role = 'staff' AND blood_bank_id IS NOT NULL)`

**Indexes:**
- `uq_users_username` (unique B-tree on `username`)
- `ix_users_blood_bank_id` (B-tree on `blood_bank_id`)

---

### 3.2 `blood_banks`
Stores registered blood bank facilities and their verified geographic coordinates.

| Column | Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | NO | `IDENTITY` | Primary Key (`pk_blood_banks`) |
| `name` | `VARCHAR(150)` | NO | — | Official facility name |
| `address` | `TEXT` | NO | — | Full street address, city, state, pincode |
| `phone` | `VARCHAR(20)` | NO | — | Contact phone number for seeker calls |
| `latitude` | `DOUBLE PRECISION` | NO | — | Check: `latitude >= -90.0 AND latitude <= 90.0` |
| `longitude` | `DOUBLE PRECISION` | NO | — | Check: `longitude >= -180.0 AND longitude <= 180.0` |
| `is_active` | `BOOLEAN` | NO | `TRUE` | Deactivated (`FALSE`) banks excluded from public search |
| `stock_last_updated_at` | `TIMESTAMPTZ` | YES | `NULL` | Timestamp of most recent successful stock update; `NULL` until first staff update (treated as outdated or never updated) |
| `created_at` | `TIMESTAMPTZ` | NO | `NOW()` | Server-generated UTC timestamp |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Updated on bank detail edits |

> **Freshness Note:** When a blood bank is first created with initial zero stock (`0` units across all 8 groups), `stock_last_updated_at` starts as `NULL` (or initialization timestamp — recommended `NULL` so `"MAY BE OUTDATED"` / `"Not yet updated by staff"` is accurate until staff verifies and submits actual stock; since `units_available = 0`, newly created banks do not appear in public search until staff records positive stock, at which point `stock_last_updated_at` is set to the exact server timestamp of that submission).

**Check Constraints:**
- `ck_blood_banks_latitude`: `latitude >= -90.0 AND latitude <= 90.0`
- `ck_blood_banks_longitude`: `longitude >= -180.0 AND longitude <= 180.0`

**Indexes:**
- `ix_blood_banks_active_coords` (`is_active, latitude, longitude`) — accelerates spatial bounding-box search queries.

---

### 3.3 `blood_stock`
Stores current inventory per blood group for each blood bank. Every blood bank owns **exactly 8 rows**.

| Column | Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | NO | `IDENTITY` | Primary Key (`pk_blood_stock`) |
| `blood_bank_id` | `INTEGER` | NO | — | FK -> `blood_banks.id` (`ON DELETE CASCADE`) |
| `blood_group` | `VARCHAR(4)` | NO | — | Check: `blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')` |
| `units_available` | `INTEGER` | NO | `0` | Check: `units_available >= 0` |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Per-group timestamp updated when that blood group's count changes (or on submission) |

**Unique & Check Constraints:**
- `uq_blood_stock_bank_group`: `UNIQUE (blood_bank_id, blood_group)`
- `ck_blood_stock_blood_group`: `blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')`
- `ck_blood_stock_units_non_negative`: `units_available >= 0`

**Indexes:**
- `uq_blood_stock_bank_group` (unique B-tree on `(blood_bank_id, blood_group)`)
- `ix_blood_stock_group_units` (B-tree on `(blood_group, units_available)`) — speeds up seeker filter `blood_group = :bg AND units_available > 0`.

---

### 3.4 `stock_update_logs`
Append-only audit log preserving accountability for every stock submission.

| Column | Type | Nullable | Default | Constraints / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | NO | `IDENTITY` | Primary Key (`pk_stock_update_logs`) |
| `blood_bank_id` | `INTEGER` | NO | — | FK -> `blood_banks.id` (`ON DELETE RESTRICT`) |
| `user_id` | `INTEGER` | NO | — | FK -> `users.id` (`ON DELETE RESTRICT`) |
| `old_values` | `JSONB` | NO | — | Snapshot before update, e.g. `{"A+": 5, "A-": 2, ...}` |
| `new_values` | `JSONB` | NO | — | Snapshot after update, e.g. `{"A+": 8, "A-": 2, ...}` |
| `updated_at` | `TIMESTAMPTZ` | NO | `NOW()` | Server-generated UTC timestamp of the audit event |

**Indexes:**
- `ix_stock_update_logs_bank_time` (`blood_bank_id, updated_at DESC`) — optimizes staff/admin history queries.
- `ix_stock_update_logs_user_id` (`user_id`)

---

## 4. Relationships Summary

- **`blood_banks` (1) $\leftrightarrow$ (N) `users`:** One blood bank can have multiple staff users. Each staff user has `blood_bank_id` pointing to exactly one bank; admin users have `blood_bank_id = NULL`.
- **`blood_banks` (1) $\leftrightarrow$ (8) `blood_stock`:** One blood bank has exactly eight stock records, created atomically at bank registration.
- **`blood_banks` (1) $\leftrightarrow$ (N) `stock_update_logs`:** Every stock submission records an immutable log entry tied to the bank.
- **`users` (1) $\leftrightarrow$ (N) `stock_update_logs`:** Every stock submission records the authenticated staff `user_id` responsible for the change.

---

## 5. Transaction Boundaries & Concurrency Control

1. **Bank Creation (`POST /api/v1/admin/blood-banks`):**
   - Single transaction inserts the `blood_banks` row and all 8 `blood_stock` rows (`units_available = 0`).
   - If any insert fails, the entire bank creation rolls back so partial banks with missing blood groups can never exist.
2. **Stock Update (`PUT /api/v1/staff/blood-stock`):**
   - Single transaction locks the 8 `blood_stock` rows for `current_user.blood_bank_id` using `SELECT ... FOR UPDATE` (preventing lost updates if two staff members from the same bank save concurrently).
   - Validates all 8 quantities (`>= 0`).
   - Captures `old_values` and `new_values`.
   - Updates `blood_stock` rows, updates `blood_banks.stock_last_updated_at`, and inserts into `stock_update_logs`.
   - Commits atomically; any failure rolls back all changes without advancing `stock_last_updated_at`.
3. **Soft Deactivation (`PATCH /api/v1/admin/blood-banks/{id}/deactivate`):**
   - Sets `blood_banks.is_active = FALSE` and `updated_at = NOW()`.
   - Does **not** delete bank, stock, or audit logs, preserving historical accountability while immediately excluding the bank from public search.
