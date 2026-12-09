import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { LoginFormCard } from '../components/auth/LoginFormCard';
import { useAuth } from '../hooks/useAuth';
import { PublicLayout } from '../layouts/PublicLayout';

export function AdminLoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user?.role === 'admin') {
      navigate('/admin/dashboard', { replace: true });
    }
  }, [user, navigate]);

  const handleLogin = async (username: string, password: string) => {
    await login({ username, password }, 'admin');
    navigate('/admin/dashboard');
  };

  return (
    <PublicLayout>
      <LoginFormCard
        title="Administrator Login"
        subtitle="Sign in to manage registered blood banks, facility coordinates, and staff accounts."
        badgeText="Admin Portal"
        icon={<ShieldCheck className="h-5 w-5" aria-hidden="true" />}
        alternatePortalLabel="Staff Login →"
        alternatePortalTo="/staff/login"
        demoCredentials={[
          {
            label: 'System Administrator',
            username: 'admin_demo',
            password: 'DemoAdmin@123',
          },
        ]}
        onSubmit={handleLogin}
      />
    </PublicLayout>
  );
}
