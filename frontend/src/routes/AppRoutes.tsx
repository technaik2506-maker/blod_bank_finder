import { Route, Routes } from 'react-router-dom';
import { AdminDashboardPage } from '../pages/AdminDashboardPage';
import { AdminLoginPage } from '../pages/AdminLoginPage';
import { AdminStaffPage } from '../pages/AdminStaffPage';
import { BloodBankFormPage } from '../pages/BloodBankFormPage';
import { LandingPage } from '../pages/LandingPage';
import { NotFoundPage } from '../pages/NotFoundPage';
import { SearchResultsPage } from '../pages/SearchResultsPage';
import { StaffDashboardPage } from '../pages/StaffDashboardPage';
import { StaffLoginPage } from '../pages/StaffLoginPage';
import { ProtectedRoute } from './ProtectedRoute';

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/search" element={<SearchResultsPage />} />

      <Route path="/staff/login" element={<StaffLoginPage />} />
      <Route
        path="/staff/dashboard"
        element={
          <ProtectedRoute allowedRole="staff">
            <StaffDashboardPage />
          </ProtectedRoute>
        }
      />

      <Route path="/admin/login" element={<AdminLoginPage />} />
      <Route
        path="/admin/dashboard"
        element={
          <ProtectedRoute allowedRole="admin">
            <AdminDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/blood-banks/new"
        element={
          <ProtectedRoute allowedRole="admin">
            <BloodBankFormPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/blood-banks/:id/edit"
        element={
          <ProtectedRoute allowedRole="admin">
            <BloodBankFormPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/staff"
        element={
          <ProtectedRoute allowedRole="admin">
            <AdminStaffPage />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
