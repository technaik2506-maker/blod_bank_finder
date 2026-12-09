import { Clock, MapPin, Navigation, Phone } from 'lucide-react';
import type { SearchResultBank } from '../../types/bloodBank';
import { formatRelativeAge, formatTimestamp } from '../../utils/formatters';
import { StockStatusBadge } from './StockStatusBadge';

interface BloodBankCardProps {
  bank: SearchResultBank;
  isSelected: boolean;
  onSelect: (bankId: number) => void;
}

export function BloodBankCard({
  bank,
  isSelected,
  onSelect,
}: BloodBankCardProps) {
  const safeDirectionsUrl =
    /^https?:\/\//i.test(bank.directions_url) ? bank.directions_url : '#';
  const safeTelHref = `tel:${bank.phone.replace(/[^\d+()\s-]/g, '')}`;

  return (
    <article
      id={`bank-card-${bank.id}`}
      onClick={() => onSelect(bank.id)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          onSelect(bank.id);
        }
      }}
      tabIndex={0}
      aria-selected={isSelected}
      className={`cursor-pointer rounded-xl border bg-white p-5 transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 ${
        isSelected
          ? 'border-brand-600 ring-2 ring-brand-100 shadow-elevated'
          : 'border-slate-200 shadow-card hover:border-slate-300'
      }`}
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold text-slate-900">
              {bank.name}
            </h3>
            <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
              {bank.distance_km.toFixed(1)} km away
            </span>
          </div>
          <p className="mt-1.5 flex items-start gap-1.5 text-sm text-slate-600">
            <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <span>{bank.address}</span>
          </p>
        </div>

        <div className="flex shrink-0 items-center gap-2 sm:flex-col sm:items-end">
          <div className="rounded-lg border border-brand-200 bg-brand-50 px-3 py-1.5 text-center">
            <span className="block text-[11px] font-semibold uppercase tracking-wide text-brand-700">
              {bank.blood_group} Units
            </span>
            <span className="text-lg font-bold text-brand-700">
              {bank.units_available}
            </span>
          </div>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
          <StockStatusBadge isOutdated={bank.is_outdated} />
          <span
            className="inline-flex items-center gap-1"
            title={formatTimestamp(bank.stock_last_updated_at)}
          >
            <Clock className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
            Updated {formatRelativeAge(bank.stock_last_updated_at)} (
            {formatTimestamp(bank.stock_last_updated_at)})
          </span>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2.5">
        <a
          href={safeTelHref}
          onClick={(e) => e.stopPropagation()}
          className="inline-flex h-9 items-center justify-center gap-1.5 rounded-lg bg-brand-600 px-3.5 text-sm font-medium text-white shadow-sm hover:bg-brand-700"
        >
          <Phone className="h-4 w-4" aria-hidden="true" />
          Call ({bank.phone})
        </a>

        <a
          href={safeDirectionsUrl}
          target="_blank"
          rel="noopener noreferrer"
          onClick={(e) => e.stopPropagation()}
          className="inline-flex h-9 items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <Navigation className="h-4 w-4 text-slate-500" aria-hidden="true" />
          Directions
        </a>
      </div>
    </article>
  );
}
