import { AlertCircle } from 'lucide-react';
import type { ReactNode } from 'react';

interface ErrorMessageProps {
  title?: string;
  message: string;
  action?: ReactNode;
}

export function ErrorMessage({
  title = 'Unable to complete request',
  message,
  action,
}: ErrorMessageProps) {
  return (
    <div
      role="alert"
      className="flex flex-col gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-red-900 sm:flex-row sm:items-start sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" aria-hidden="true" />
        <div>
          <h3 className="text-sm font-semibold">{title}</h3>
          <p className="mt-0.5 text-sm text-red-800">{message}</p>
        </div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
