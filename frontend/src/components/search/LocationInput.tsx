import { Crosshair, MapPin } from 'lucide-react';
import { Button } from '../ui/Button';

interface LocationInputProps {
  value: string;
  onChange: (val: string) => void;
  onUseMyLocation: () => void;
  isLocating: boolean;
  usingGpsLabel?: string | null;
  onClearGps?: () => void;
  error?: string | null;
}

export function LocationInput({
  value,
  onChange,
  onUseMyLocation,
  isLocating,
  usingGpsLabel,
  onClearGps,
  error,
}: LocationInputProps) {
  return (
    <div>
      <label
        htmlFor="search-location-input"
        className="mb-2 block text-sm font-medium text-slate-800"
      >
        Location (City or Pincode)
      </label>

      <div className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <MapPin
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
            aria-hidden="true"
          />
          <input
            id="search-location-input"
            type="text"
            value={value}
            onChange={(e) => {
              if (usingGpsLabel && onClearGps) {
                onClearGps();
              }
              onChange(e.target.value);
            }}
            placeholder="Enter city or pincode (e.g., Pune or 411001)"
            aria-invalid={Boolean(error)}
            className={`h-10 w-full rounded-lg border bg-white pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 ${
              error
                ? 'border-red-500 focus:border-red-500 focus:ring-red-200'
                : 'border-slate-300 focus:border-brand-600 focus:ring-brand-100'
            }`}
          />
        </div>

        <Button
          type="button"
          variant="outline"
          onClick={onUseMyLocation}
          isLoading={isLocating}
          leftIcon={<Crosshair className="h-4 w-4 text-brand-600" />}
          className="shrink-0"
        >
          Use my location
        </Button>
      </div>

      {usingGpsLabel && (
        <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 rounded-md bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-800 border border-emerald-200">
          <span>Using GPS: {usingGpsLabel}</span>
          {onClearGps && (
            <button
              type="button"
              onClick={onClearGps}
              className="font-semibold underline hover:text-emerald-950"
            >
              Switch to city/pincode
            </button>
          )}
        </div>
      )}

      {error && (
        <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
          {error}
        </p>
      )}
    </div>
  );
}
