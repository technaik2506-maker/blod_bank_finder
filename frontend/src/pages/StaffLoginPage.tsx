import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Building2 } from 'lucide-react';
import { LoginFormCard } from '../components/auth/LoginFormCard';
import { useAuth } from '../hooks/useAuth';
import { PublicLayout } from '../layouts/PublicLayout';

export function StaffLoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user?.role === 'staff') {
      navigate('/staff/dashboard', { replace: true });
    }
  }, [user, navigate]);

  const handleLogin = async (username: string, password: string) => {
    await login({ username, password }, 'staff');
    navigate('/staff/dashboard');
  };

  return (
    <PublicLayout>
      <LoginFormCard
        title="Blood Bank Staff Login"
        subtitle="Sign in to view and update unit counts exclusively for your assigned blood bank."
        badgeText="Staff Portal"
        icon={<Building2 className="h-5 w-5" aria-hidden="true" />}
        alternatePortalLabel="Administrator Login →"
        alternatePortalTo="/admin/login"
        onSubmit={handleLogin}
      />
    </PublicLayout>
  );
}
