import { Link } from 'react-router-dom';
import { Droplet, PhoneCall } from 'lucide-react';
import { IS_MOCK_MODE } from '../../services';
import {
  NATIONAL_EMERGENCY_NUMBER,
  PUBLIC_DISCLAIMER,
} from '../../types/bloodBank';

export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-3">
          <div>
            <div className="flex items-center gap-2 text-slate-900">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
                <Droplet className="h-4 w-4" aria-hidden="true" />
              </span>
              <span className="font-bold tracking-tight">Blood Bank Finder</span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Helping seekers quickly locate nearby blood banks with verified
              group-specific stock, distance calculations, and direct contact tools.
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Navigation
            </h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link to="/" className="text-slate-700 hover:text-brand-600">
                  Public Search
                </Link>
              </li>
              <li>
                <Link to="/staff/login" className="text-slate-700 hover:text-brand-600">
                  Blood Bank Staff Login
                </Link>
              </li>
              <li>
                <Link to="/admin/login" className="text-slate-700 hover:text-brand-600">
                  Administrator Login
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Emergency & Notice
            </h3>
            <p className="mt-3 text-xs leading-relaxed text-slate-600">
              {PUBLIC_DISCLAIMER}
            </p>
            <a
              href={`tel:${NATIONAL_EMERGENCY_NUMBER}`}
              className="mt-3 inline-flex items-center gap-2 rounded-lg border border-brand-200 bg-brand-50 px-3 py-2 text-xs font-semibold text-brand-700 hover:bg-brand-100"
            >
              <PhoneCall className="h-4 w-4" aria-hidden="true" />
              India National Emergency: {NATIONAL_EMERGENCY_NUMBER}
            </a>
          </div>
        </div>

        <div className="mt-8 flex flex-col gap-2 border-t border-slate-100 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
          <p>
            Blood Bank Finder
            {IS_MOCK_MODE ? ' — Development Mock Data Mode' : ' — Real-Time Availability Portal'}
          </p>
          <p>Maps powered by Leaflet &amp; OpenStreetMap contributors</p>
        </div>
      </div>
    </footer>
  );
}
