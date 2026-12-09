# Frontend Architecture — Blood Bank Finder

> **Status:** Implemented in Phase 02 (using frontend-only mock data and mock services).

## 1. Overview

The frontend is a responsive Single-Page Application (SPA) built with **React 18**, **Vite**, **TypeScript**, **Tailwind CSS**, **React Router v7**, **Axios**, **React-Leaflet / Leaflet**, and **Lucide React** icons.

It is structured so UI components remain decoupled from data access through explicit TypeScript service contracts (`src/services/contracts.ts`), enabling seamless replacement of Phase 02 mock services with Phase 06 Axios backend calls without modifying page or component logic.

---

## 2. Design System

- **Brand Identity:** Clean healthcare-focused interface prioritizing clarity under emergency conditions.
- **Color Palette (`tailwind.config.ts`):**
  - Primary Accent: Deep healthcare red (`brand-600: #B91C1C`, `brand-500: #DC2626`, `brand-50: #FEF2F2`).
  - Canvas & Surfaces: Light neutral (`surface-canvas: #F8FAFC`), crisp white cards (`#FFFFFF`), subtle borders (`#E2E8F0`).
  - Typography: Dark charcoal (`#0F172A` / `#334155`) with Inter font stack.
  - Status Semantics: Emerald for fresh stock / active facilities, Amber for `"MAY BE OUTDATED"` (>24h) and demo notices, Red for errors and destructive actions.
- **Layout Principles:** Generous whitespace, subtle card shadows (`shadow-card`, `shadow-elevated`), rounded corners (`rounded-xl`), zero excessive gradients or distracting animations, and accessible keyboard focus rings.

---

## 3. Routing Architecture (`src/routes/`)

| Path | Page Component | Access Scope (Phase 02 Demo) |
| :--- | :--- | :--- |
| `/` | `LandingPage` | Public (Hero + Blood Search + How It Works + About + Emergency `112`) |
| `/search` | `SearchResultsPage` | Public (Synchronized result cards + Leaflet map + Disclaimer + `112`) |
| `/staff/login` | `StaffLoginPage` | Public (Demo Staff Authentication) |
| `/staff/dashboard` | `StaffDashboardPage` | `ProtectedRoute` (`staff` role demo guard) |
| `/admin/login` | `AdminLoginPage` | Public (Demo Admin Authentication) |
| `/admin/dashboard` | `AdminDashboardPage` | `ProtectedRoute` (`admin` role demo guard) |
| `/admin/blood-banks/new` | `BloodBankFormPage` | `ProtectedRoute` (`admin` role demo guard) |
| `/admin/blood-banks/:id/edit` | `BloodBankFormPage` | `ProtectedRoute` (`admin` role demo guard) |
| `/admin/staff` | `AdminStaffPage` | `ProtectedRoute` (`admin` role demo guard) |
| `*` | `NotFoundPage` | Public 404 fallback |

> **Security Note:** `ProtectedRoute` in Phase 02 is strictly a client-side UX guard backed by `sessionStorage` and mock accounts. Real security, JWT `HttpOnly` cookies, Argon2id verification, and server-side RBAC are implemented in Phase 05 and integrated in Phase 06.

---

## 4. Component & Folder Structure (`frontend/src/`)

- **`pages/`**: Route-level views (`LandingPage`, `SearchResultsPage`, `StaffLoginPage`, `StaffDashboardPage`, `AdminLoginPage`, `AdminDashboardPage`, `BloodBankFormPage`, `AdminStaffPage`, `NotFoundPage`).
- **`layouts/`**:
  - `PublicLayout`: Sticky `Navbar`, main content slot, `Footer`.
  - `DashboardLayout`: Responsive `DashboardSidebar` (collapsible mobile drawer), `DashboardHeader` with logout, and main workspace.
- **`components/`**:
  - `ui/`: Reusable primitives (`Button`, `Input`, `Select`, `Modal`, `ConfirmationDialog`, `LoadingSkeleton`, `EmptyState`, `ErrorMessage`, `ToastNotification`, `StatCard`, `DataTable`).
  - `search/`: `BloodGroupSelector`, `RadiusSelector`, `LocationInput`, `BloodBankCard`, `BloodBankMap`, `StockStatusBadge`, `DisclaimerBanner`.
  - `staff/`: `StockTable` (8 blood group editor with non-negative integer validation).
  - `auth/`: `LoginFormCard` (shared login UI with password visibility toggle, validation, and explicit demo notice).
- **`context/` & `hooks/`**: `AuthContext`, `useAuth`, `useGeolocation`, `useBloodSearch`, `useToast`.
- **`types/` & `utils/`**: Domain DTOs (`bloodBank.ts`, `auth.ts`), Haversine distance (`geo.ts`), and timestamp/freshness helpers (`formatters.ts`).

---

## 5. Mock Data & Service Layer (`src/mocks/`, `src/services/`)

- **Mock Datasets:**
  - `src/mocks/bloodBanks.ts`: 8 clearly labeled demonstration blood banks across Pune & Mumbai (including active, inactive, fresh, and >24h outdated entries) plus deterministic geocoding coordinates (`MOCK_GEOCODED_LOCATIONS`).
  - `src/mocks/bloodStock.ts`: Initial 8-blood-group stock records per bank and initial `stock_update_logs`.
  - `src/mocks/users.ts`: Demo admin (`admin_demo`) and staff accounts (`staff_civic_01`, `staff_mercy_01`, inactive `staff_westside_01`).
- **Mock Services (`src/services/mock/`):**
  - `mockStore.ts`: In-memory state shared across search, staff, and admin services during a browser session so edits, stock updates, and deactivations reflect immediately in search results.
  - `searchService.ts`: Uses real Haversine distance calculation, filters active banks with `units_available > 0` within radius, sorts ascending by distance, and computes `MAY BE OUTDATED` when `stock_last_updated_at` exceeds 24 hours.
  - `staffService.ts`, `adminService.ts`, `authService.ts`: Implement `IStaffService`, `IAdminService`, and `IAuthService`.

---

## 6. Known Limitations (Phase 02) & Future Integration Points

1. **In-Memory Mock Persistence:** Mock edits reset on full page reload (`sessionStorage` preserves only the demo login ID). Phase 04/06 replaces this with PostgreSQL persistence.
2. **Client-Side Geocoding Lookup:** City/pincode searches currently resolve only against `MOCK_GEOCODED_LOCATIONS` (`Pune`, `411001`, `Kothrud`, `Pimpri`, `Mumbai`, `400001`, `Bandra`, `Delhi`). Phase 03/06 connects to the backend geocoding adapter.
3. **Demo Authentication:** Passwords and role checks are simulated in `mockAuthService.ts` and are clearly labeled as non-production demo logins. Phase 05/06 switches `src/services/index.ts` to real Axios implementations using `apiClient.ts` (`withCredentials: true` + `X-CSRF-Token`).
