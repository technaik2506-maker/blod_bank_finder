import type { ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { Droplet } from 'lucide-react';
import { IS_MOCK_MODE } from '../../services';

export interface SidebarNavItem {
  label: string;
  to: string;
  icon: ReactNode;
  end?: boolean;
}

interface DashboardSidebarProps {
  title: string;
  subtitle: string;
  items: SidebarNavItem[];
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function DashboardSidebar({
  title,
  subtitle,
  items,
  mobileOpen,
  onCloseMobile,
}: DashboardSidebarProps) {
  const navContent = (
    <div className="flex h-full flex-col bg-white border-r border-slate-200">
      <div className="flex items-center gap-2.5 border-b border-slate-200 px-5 py-4">
        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white">
          <Droplet className="h-5 w-5" aria-hidden="true" />
        </span>
        <div className="min-w-0">
          <p className="truncate text-sm font-bold text-slate-900">{title}</p>
          <p className="truncate text-xs text-slate-500">{subtitle}</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3" aria-label="Dashboard navigation">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={onCloseMobile}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-brand-50 text-brand-700'
                  : 'text-slate-700 hover:bg-slate-100 hover:text-slate-900'
              }`
            }
          >
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-200 p-4">
        {IS_MOCK_MODE ? (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <p className="font-semibold">Development Mock Mode</p>
            <p className="mt-0.5 text-amber-800">
              VITE_USE_MOCK_DATA=true is active. Updates stay in local mock memory.
            </p>
          </div>
        ) : (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
            <p className="font-semibold text-slate-800">Protected Workspace</p>
            <p className="mt-0.5">
              Changes are saved directly to the database with audit logging.
            </p>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden w-64 shrink-0 lg:block">{navContent}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside className="relative z-10 w-64 max-w-[80vw]">{navContent}</aside>
        </div>
      )}
    </>
  );
}
