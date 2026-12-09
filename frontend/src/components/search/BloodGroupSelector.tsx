import { BLOOD_GROUPS, type BloodGroup } from '../../types/bloodBank';

interface BloodGroupSelectorProps {
  value: BloodGroup;
  onChange: (group: BloodGroup) => void;
  label?: string;
}

export function BloodGroupSelector({
  value,
  onChange,
  label = 'Blood Group Required',
}: BloodGroupSelectorProps) {
  return (
    <div>
      <span className="mb-2 block text-sm font-medium text-slate-800">
        {label}
      </span>
      <div
        role="radiogroup"
        aria-label={label}
        className="grid grid-cols-4 gap-2 sm:grid-cols-8"
      >
        {BLOOD_GROUPS.map((group) => {
          const selected = value === group;
          return (
            <button
              key={group}
              type="button"
              role="radio"
              aria-checked={selected}
              onClick={() => onChange(group)}
              className={`flex h-10 items-center justify-center rounded-lg border text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-1 ${
                selected
                  ? 'border-brand-600 bg-brand-600 text-white shadow-sm'
                  : 'border-slate-300 bg-white text-slate-800 hover:border-brand-300 hover:bg-brand-50/60'
              }`}
            >
              {group}
            </button>
          );
        })}
      </div>
    </div>
  );
}
