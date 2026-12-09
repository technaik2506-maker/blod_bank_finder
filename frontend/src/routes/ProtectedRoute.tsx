import type { ReactNode } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { LoadingSkeleton } from '../components/ui/LoadingSkeleton';
import { useAuth } from '../hooks/useAuth';
import type { UserRole } from '../types/auth';

interface ProtectedRouteProps {
  allowedRole: UserRole;
  children: ReactNode;
}

/**
 * Frontend navigation guard for role-specific dashboards.
 * NOTE: Backend JWT + RBAC dependencies enforce real authorization on all API endpoints.
 */
export function ProtectedRoute({ allowedRole, children }: ProtectedRouteProps) {
  const { user, isInitializing } = useAuth();

  if (isInitializing) {
    return (
      <div className="mx-auto max-w-4xl p-6">
        <LoadingSkeleton rows={3} variant="cards" />
      </div>
    );
  }

  if (!user) {
    return (
      <Navigate
        to={allowedRole === 'admin' ? '/admin/login' : '/staff/login'}
        replace
      />
    );
  }

  if (user.role !== allowedRole) {
    const dashboardPath =
      user.role === 'admin' ? '/admin/dashboard' : '/staff/dashboard';
    return (
      <div className="mx-auto max-w-lg px-4 py-16">
        <div
          role="alert"
          className="rounded-2xl border border-red-200 bg-white p-6 text-center shadow-card"
        >
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-red-50 text-brand-600">
            <ShieldAlert className="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 className="mt-4 text-lg font-bold text-slate-900">
            Access Restricted (403)
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            Your signed-in account ({user.role}) does not have permission to view
            the {allowedRole} portal.
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <Link
              to={dashboardPath}
              className="inline-flex items-center rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Go to My Dashboard
            </Link>
            <Link
              to="/"
              className="inline-flex items-center rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Public Search
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
