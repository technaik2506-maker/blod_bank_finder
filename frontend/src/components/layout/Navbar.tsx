import { useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { Droplet, Menu, PhoneCall, X } from 'lucide-react';
import { NATIONAL_EMERGENCY_NUMBER } from '../../types/bloodBank';

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();

  const closeMenu = () => setMobileOpen(false);

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `text-sm font-medium transition-colors ${
      isActive ? 'text-brand-600' : 'text-slate-700 hover:text-brand-600'
    }`;

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link
          to="/"
          onClick={closeMenu}
          className="flex items-center gap-2.5 text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 rounded-lg"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-white shadow-sm">
            <Droplet className="h-5 w-5" aria-hidden="true" />
          </span>
          <span className="text-base font-bold tracking-tight sm:text-lg">
            Blood Bank Finder
          </span>
        </Link>

        <nav className="hidden items-center gap-6 md:flex" aria-label="Main navigation">
          <NavLink to="/" end className={navLinkClass}>
            Home
          </NavLink>
          <a
            href={location.pathname === '/' ? '#how-it-works' : '/#how-it-works'}
            className="text-sm font-medium text-slate-700 hover:text-brand-600"
          >
            How it works
          </a>
          <a
            href={location.pathname === '/' ? '#about' : '/#about'}
            className="text-sm font-medium text-slate-700 hover:text-brand-600"
          >
            About
          </a>
          <div className="h-4 w-px bg-slate-200" aria-hidden="true" />
          <NavLink to="/staff/login" className={navLinkClass}>
            Staff login
          </NavLink>
          <NavLink
            to="/admin/login"
            className={({ isActive }) =>
              `rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors ${
                isActive
                  ? 'border-brand-600 bg-brand-50 text-brand-700'
                  : 'border-slate-300 text-slate-700 hover:border-slate-400 hover:bg-slate-50'
              }`
            }
          >
            Admin login
          </NavLink>
          <a
            href={`tel:${NATIONAL_EMERGENCY_NUMBER}`}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-50 px-2.5 py-1.5 text-xs font-semibold text-brand-700 border border-brand-200 hover:bg-brand-100"
          >
            <PhoneCall className="h-3.5 w-3.5" aria-hidden="true" />
            Emergency {NATIONAL_EMERGENCY_NUMBER}
          </a>
        </nav>

        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="inline-flex items-center justify-center rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-100 md:hidden"
          aria-expanded={mobileOpen}
          aria-label="Toggle navigation menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-4 md:hidden">
          <nav className="flex flex-col gap-3" aria-label="Mobile navigation">
            <NavLink to="/" end onClick={closeMenu} className={navLinkClass}>
              Home
            </NavLink>
            <a
              href="/#how-it-works"
              onClick={closeMenu}
              className="text-sm font-medium text-slate-700 hover:text-brand-600"
            >
              How it works
            </a>
            <a
              href="/#about"
              onClick={closeMenu}
              className="text-sm font-medium text-slate-700 hover:text-brand-600"
            >
              About
            </a>
            <div className="my-1 border-t border-slate-100" />
            <NavLink to="/staff/login" onClick={closeMenu} className={navLinkClass}>
              Staff login
            </NavLink>
            <NavLink to="/admin/login" onClick={closeMenu} className={navLinkClass}>
              Admin login
            </NavLink>
            <a
              href={`tel:${NATIONAL_EMERGENCY_NUMBER}`}
              className="mt-1 inline-flex w-fit items-center gap-1.5 rounded-lg bg-brand-50 px-3 py-2 text-xs font-semibold text-brand-700 border border-brand-200"
            >
              <PhoneCall className="h-3.5 w-3.5" aria-hidden="true" />
              National Emergency: {NATIONAL_EMERGENCY_NUMBER}
            </a>
          </nav>
        </div>
      )}
    </header>
  );
}
