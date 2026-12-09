import { AlertTriangle, CheckCircle2 } from 'lucide-react';

interface StockStatusBadgeProps {
  isOutdated: boolean;
}

export function StockStatusBadge({ isOutdated }: StockStatusBadgeProps) {
  if (isOutdated) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-900">
        <AlertTriangle className="h-3.5 w-3.5 text-amber-600" aria-hidden="true" />
        MAY BE OUTDATED
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-800">
      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" aria-hidden="true" />
      Recently Updated
    </span>
  );
}
