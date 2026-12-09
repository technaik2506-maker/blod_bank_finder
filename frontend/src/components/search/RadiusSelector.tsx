import { SEARCH_RADII, type SearchRadius } from '../../types/bloodBank';

interface RadiusSelectorProps {
  value: SearchRadius;
  onChange: (radius: SearchRadius) => void;
  label?: string;
}

export function RadiusSelector({
  value,
  onChange,
  label = 'Search Radius',
}: RadiusSelectorProps) {
  return (
    <div>
      <span className="mb-2 block text-sm font-medium text-slate-800">
        {label}
      </span>
      <div
        role="radiogroup"
        aria-label={label}
        className="grid grid-cols-3 gap-2"
      >
        {SEARCH_RADII.map((radius) => {
          const selected = value === radius;
          return (
            <button
              key={radius}
              type="button"
              role="radio"
              aria-checked={selected}
              onClick={() => onChange(radius)}
              className={`flex h-10 items-center justify-center rounded-lg border text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-1 ${
                selected
                  ? 'border-brand-600 bg-brand-50 text-brand-700 font-semibold'
                  : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
              }`}
            >
              {radius} km
            </button>
          );
        })}
      </div>
    </div>
  );
}
