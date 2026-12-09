import { useState, type ReactNode } from 'react';
import { useNavigate } from 'react-router-dom';
import { DashboardHeader } from '../components/layout/DashboardHeader';
import {
  DashboardSidebar,
  type SidebarNavItem,
} from '../components/layout/DashboardSidebar';
import { useAuth } from '../hooks/useAuth';

interface DashboardLayoutProps {
  title: string;
  subtitle: string;
  pageTitle: string;
  navItems: SidebarNavItem[];
  children: ReactNode;
}

export function DashboardLayout({
  title,
  subtitle,
  pageTitle,
  navItems,
  children,
}: DashboardLayoutProps) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  if (!user) return null;

  const handleLogout = async () => {
    const targetLogin = user.role === 'admin' ? '/admin/login' : '/staff/login';
    await logout();
    navigate(targetLogin);
  };

  return (
    <div className="flex min-h-screen bg-surface-canvas text-slate-900">
      <DashboardSidebar
        title={title}
        subtitle={subtitle}
        items={navItems}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <DashboardHeader
          user={user}
          pageTitle={pageTitle}
          onOpenMobileNav={() => setMobileOpen(true)}
          onLogout={handleLogout}
        />
        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
