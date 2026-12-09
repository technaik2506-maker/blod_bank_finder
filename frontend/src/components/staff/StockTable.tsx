import type { BloodGroup, BloodStockItem } from '../../types/bloodBank';
import { formatTimestamp } from '../../utils/formatters';

interface StockTableProps {
  stocks: BloodStockItem[];
  draftValues: Record<BloodGroup, string>;
  errors: Partial<Record<BloodGroup, string>>;
  onChangeValue: (group: BloodGroup, rawValue: string) => void;
  disabled?: boolean;
}

export function StockTable({
  stocks,
  draftValues,
  errors,
  onChangeValue,
  disabled = false,
}: StockTableProps) {
  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-card">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50">
            <tr>
              <th
                scope="col"
                className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-slate-600"
              >
                Blood Group
              </th>
              <th
                scope="col"
                className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-slate-600"
              >
                Current Saved Units
              </th>
              <th
                scope="col"
                className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-slate-600"
              >
                New Quantity (Units)
              </th>
              <th
                scope="col"
                className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-slate-600"
              >
                Last Group Update
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {stocks.map((item) => {
              const draft = draftValues[item.blood_group] ?? String(item.units_available);
              const fieldError = errors[item.blood_group];
              const isModified = draft !== String(item.units_available);

              return (
                <tr
                  key={item.blood_group}
                  className={isModified ? 'bg-brand-50/30' : 'hover:bg-slate-50/70'}
                >
                  <td className="px-4 py-3.5">
                    <span className="inline-flex h-8 w-12 items-center justify-center rounded-md border border-brand-200 bg-brand-50 text-sm font-bold text-brand-700">
                      {item.blood_group}
                    </span>
                  </td>
                  <td className="px-4 py-3.5 font-medium text-slate-800">
                    {item.units_available} units
                  </td>
                  <td className="px-4 py-3.5">
                    <div className="max-w-[160px]">
                      <input
                        type="number"
                        min={0}
                        step={1}
                        inputMode="numeric"
                        disabled={disabled}
                        aria-label={`Units available for ${item.blood_group}`}
                        value={draft}
                        onChange={(e) =>
                          onChangeValue(item.blood_group, e.target.value)
                        }
                        className={`h-9 w-full rounded-lg border px-3 text-sm font-medium text-slate-900 focus:outline-none focus:ring-2 ${
                          fieldError
                            ? 'border-red-500 focus:border-red-500 focus:ring-red-200'
                            : 'border-slate-300 focus:border-brand-600 focus:ring-brand-100'
                        }`}
                      />
                      {fieldError && (
                        <p className="mt-1 text-xs font-medium text-red-600">
                          {fieldError}
                        </p>
                      )}
                    </div>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3.5 text-xs text-slate-500">
                    {formatTimestamp(item.updated_at)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
