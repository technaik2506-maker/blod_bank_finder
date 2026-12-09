import type { ReactNode } from 'react';
import { Navigate } from 'react-router-dom';
import { LoadingSkeleton } from '../components/ui/LoadingSkeleton';
import { useAuth } from '../hooks/useAuth';
import type { UserRole } from '../types/auth';

interface ProtectedRouteProps {
  allowedRole: UserRole;
  children: ReactNode;
}

/**
 * Temporary Phase 02 frontend navigation guard.
 * NOTE: This does NOT provide real security; backend JWT + RBAC enforcement
 * is implemented in Phase 05.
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
    return (
      <Navigate
        to={user.role === 'admin' ? '/admin/dashboard' : '/staff/dashboard'}
        replace
      />
    );
  }

  return <>{children}</>;
}
