import { AlertTriangle, PhoneCall } from 'lucide-react';
import {
  NATIONAL_EMERGENCY_NUMBER,
  PUBLIC_DISCLAIMER,
} from '../../types/bloodBank';

export function DisclaimerBanner() {
  return (
    <div
      role="note"
      aria-label="Stock availability disclaimer and emergency contact"
      className="flex flex-col gap-3 rounded-xl border border-amber-200 bg-amber-50/90 p-4 text-slate-900 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle
          className="mt-0.5 h-5 w-5 shrink-0 text-amber-700"
          aria-hidden="true"
        />
        <p className="text-sm font-medium leading-relaxed text-amber-950">
          {PUBLIC_DISCLAIMER}
        </p>
      </div>

      <a
        href={`tel:${NATIONAL_EMERGENCY_NUMBER}`}
        className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg border border-brand-300 bg-white px-3.5 py-2 text-sm font-bold text-brand-700 shadow-sm hover:bg-brand-50"
      >
        <PhoneCall className="h-4 w-4 text-brand-600" aria-hidden="true" />
        Emergency: {NATIONAL_EMERGENCY_NUMBER}
      </a>
    </div>
  );
}
