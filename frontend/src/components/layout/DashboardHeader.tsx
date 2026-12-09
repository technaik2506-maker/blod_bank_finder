import { Link } from 'react-router-dom';
import { LogOut, Menu, ExternalLink } from 'lucide-react';
import type { AuthUser } from '../../types/auth';
import { Button } from '../ui/Button';

interface DashboardHeaderProps {
  user: AuthUser;
  pageTitle: string;
  onOpenMobileNav: () => void;
  onLogout: () => void;
}

export function DashboardHeader({
  user,
  pageTitle,
  onOpenMobileNav,
  onLogout,
}: DashboardHeaderProps) {
  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileNav}
          aria-label="Open sidebar menu"
          className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>
        <h1 className="truncate text-base font-semibold text-slate-900 sm:text-lg">
          {pageTitle}
        </h1>
      </div>

      <div className="flex items-center gap-3">
        <Link
          to="/"
          className="hidden items-center gap-1 text-xs font-medium text-slate-600 hover:text-brand-600 sm:inline-flex"
        >
          Public Search
          <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
        <div className="hidden text-right sm:block">
          <p className="text-xs font-semibold text-slate-800">{user.username}</p>
          <p className="text-[11px] uppercase tracking-wide text-slate-500">
            {user.role}
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onLogout}
          leftIcon={<LogOut className="h-4 w-4" />}
        >
          <span className="hidden sm:inline">Logout</span>
        </Button>
      </div>
    </header>
  );
}
