# Blood Bank Finder — Frontend

React + Vite + TypeScript + Tailwind CSS + React-Leaflet client application for **Blood Bank Finder**.

## Environment Configuration

Copy `.env.example` to `.env` before running locally:

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_USE_MOCK_DATA=false
```

- `VITE_API_BASE_URL`: Base URL for the FastAPI REST backend (`/api/v1`). Never hardcode production domains.
- `VITE_USE_MOCK_DATA`: Must stay `false` (and is ignored in production builds). Set to `true` only if explicitly running isolated local UI development without a backend server.

## Authentication & Session Behavior

- Access tokens (`15m` JWT) are stored **exclusively in JS memory** (`src/services/tokenStore.ts`) and never written to `localStorage` or `sessionStorage`.
- Long-lived refresh sessions (`7d`) reside in a backend-managed `HttpOnly` `refresh_token` cookie (`Path=/api/v1/auth`).
- Double-submit `csrf_token` (`Path=/`) is attached automatically by Axios (`src/services/apiClient.ts`) as `X-CSRF-Token` on `POST`/`PUT`/`PATCH`/`DELETE` requests.
- On page reload, `AuthContext` calls `restoreSession()` (`POST /api/v1/auth/refresh` -> `GET /api/v1/auth/me`) when a CSRF session cookie is present.
- Multiple concurrent `401` responses share a single in-flight refresh request (`performSingleFlightRefresh()`); refresh failure clears in-memory auth state and returns the user to login.

## Scripts

```bash
npm install
npm run dev -- --host localhost --port 5173
npm test
npm run build
```

> Use `http://localhost:5173` (matching `VITE_API_BASE_URL=http://localhost:8000/api/v1`) so browser cookies remain same-site in local development.
