export function LoadingSkeleton({
  rows = 3,
  variant = 'cards',
}: {
  rows?: number;
  variant?: 'cards' | 'table';
}) {
  if (variant === 'table') {
    return (
      <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-5">
        {Array.from({ length: rows }).map((_, idx) => (
          <div key={idx} className="flex items-center gap-4 animate-pulse">
            <div className="h-4 w-1/4 rounded bg-slate-200" />
            <div className="h-4 w-2/4 rounded bg-slate-200" />
            <div className="h-4 w-1/4 rounded bg-slate-200" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {Array.from({ length: rows }).map((_, idx) => (
        <div
          key={idx}
          className="rounded-xl border border-slate-200 bg-white p-5 shadow-card animate-pulse"
        >
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-2 w-2/3">
              <div className="h-5 w-3/4 rounded bg-slate-200" />
              <div className="h-4 w-full rounded bg-slate-100" />
            </div>
            <div className="h-7 w-16 rounded-full bg-slate-200" />
          </div>
          <div className="mt-4 flex gap-3">
            <div className="h-9 w-24 rounded-lg bg-slate-200" />
            <div className="h-9 w-28 rounded-lg bg-slate-200" />
          </div>
        </div>
      ))}
    </div>
  );
}
