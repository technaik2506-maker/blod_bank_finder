# Backup and Restore Guide — Blood Bank Finder (Windows 11 & PowerShell)

Maintaining reliable database backups protects registered blood bank records, staff accounts, inventory, and `stock_update_logs` audit history before schema changes, hosting migrations, or live university demonstrations.

---

## 1. Prerequisites on Windows 11

PostgreSQL 17.12 client tools (`pg_dump.exe`, `pg_restore.exe`, `psql.exe`) are installed with PostgreSQL on Windows (typically `C:\Program Files\PostgreSQL\17\bin`).

Verify in PowerShell:

```powershell
& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" --version
```

*(Never store database passwords inside scripts committed to Git. Use `PGPASSWORD` temporarily in your PowerShell session and remove it afterward, or pass interactive prompts.)*

---

## 2. Backup Procedures

### A. Backing Up Neon Production PostgreSQL (Before Migrations / Viva)

1. Copy the **standard `postgresql://...` URI** (without `+psycopg`, since `pg_dump` uses `libpq` rather than SQLAlchemy!) from the Neon Dashboard.
2. Run a compressed custom-format dump in PowerShell:

```powershell
mkdir e:\backups -Force | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$neonLibpqUrl = "postgresql://USER:PASSWORD@HOST.aws.neon.tech/neondb?sslmode=require"

& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" `
  --format=custom `
  --no-owner `
  --no-privileges `
  --file="e:\backups\neon_blood_bank_${timestamp}.dump" `
  $neonLibpqUrl

Remove-Variable neonLibpqUrl
```

> **Note:** On Neon's free tier, Neon also provides short-window point-in-time recovery / branching (retention depends on current free-plan limits—typically 24 hours of history on the free tier). Local `.dump` files give you permanent, offline-portable recovery regardless of Neon tier changes.

### B. Backing Up Local Windows PostgreSQL (`blood_bank_finder`)

```powershell
mkdir e:\backups -Force | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" `
  -h localhost -p 5432 -U postgres -d blood_bank_finder `
  --format=custom `
  --no-owner `
  --no-privileges `
  --file="e:\backups\local_blood_bank_${timestamp}.dump"
```

---

## 3. Restore Procedures

> **WARNING:** Never run `pg_restore --clean` against a live production database without first taking a fresh backup and verifying the target database name.

### A. Restoring into a Fresh Local PostgreSQL Database (for Offline Demo Backup)

1. Create an empty local backup database:

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h localhost -p 5432 -U postgres -c "CREATE DATABASE blood_bank_finder_restore;"
```

2. Restore the `.dump` file:

```powershell
& "C:\Program Files\PostgreSQL\17\bin\pg_restore.exe" `
  -h localhost -p 5432 -U postgres `
  -d blood_bank_finder_restore `
  --no-owner `
  --no-privileges `
  "e:\backups\neon_blood_bank_YYYYMMDD_HHMMSS.dump"
```

3. Verify restored table counts (`blood_banks`, `users`, `blood_stock`, `stock_update_logs`, `alembic_version`):

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h localhost -p 5432 -U postgres -d blood_bank_finder_restore -c "SELECT (SELECT count(*) FROM blood_banks) AS banks, (SELECT count(*) FROM blood_stock) AS stocks, (SELECT count(*) FROM users) AS users, (SELECT count(*) FROM stock_update_logs) AS logs;"
```

### B. Restoring into Neon PostgreSQL (Disaster Recovery)

```powershell
$neonLibpqUrl = "postgresql://USER:PASSWORD@HOST.aws.neon.tech/neondb?sslmode=require"

& "C:\Program Files\PostgreSQL\17\bin\pg_restore.exe" `
  --clean --if-exists `
  --no-owner `
  --no-privileges `
  --dbname="$neonLibpqUrl" `
  "e:\backups\neon_blood_bank_YYYYMMDD_HHMMSS.dump"

Remove-Variable neonLibpqUrl
```

---

## 4. Pre-Viva Local Fallback Runbook

If campus Wi-Fi drops or a free-tier service is sleeping during your presentation, run the full stack locally from two PowerShell terminals:

**Terminal 1 (Backend):**
```powershell
cd e:\blod_bank_finder\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 (Frontend):**
```powershell
cd e:\blod_bank_finder\frontend
npm.cmd run dev -- --host localhost --port 5173
```

Open `http://localhost:5173` (ensure `frontend/.env` uses `VITE_API_BASE_URL=http://localhost:8000/api/v1` and `VITE_USE_MOCK_DATA=false`).
