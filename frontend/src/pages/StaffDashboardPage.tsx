import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Building2,
  Clock,
  History,
  LayoutDashboard,
  RotateCcw,
  Save,
} from 'lucide-react';
import type { SidebarNavItem } from '../components/layout/DashboardSidebar';
import { StockTable } from '../components/staff/StockTable';
import { Button } from '../components/ui/Button';
import { DataTable, type DataTableColumn } from '../components/ui/DataTable';
import { ErrorMessage } from '../components/ui/ErrorMessage';
import { LoadingSkeleton } from '../components/ui/LoadingSkeleton';
import { ToastNotification } from '../components/ui/ToastNotification';
import { useAuth } from '../hooks/useAuth';
import { useToast } from '../hooks/useToast';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { staffService } from '../services';
import {
  BLOOD_GROUPS,
  type BankStockOverview,
  type BloodGroup,
  type StockUpdateLogItem,
} from '../types/bloodBank';
import { formatRelativeAge, formatTimestamp } from '../utils/formatters';

const STAFF_NAV_ITEMS: SidebarNavItem[] = [
  {
    label: 'Stock Inventory',
    to: '/staff/dashboard',
    icon: <LayoutDashboard className="h-4 w-4" aria-hidden="true" />,
    end: true,
  },
];

function buildDraftMap(overview: BankStockOverview): Record<BloodGroup, string> {
  const map = {} as Record<BloodGroup, string>;
  for (const group of BLOOD_GROUPS) {
    const found = overview.stocks.find((s) => s.blood_group === group);
    map[group] = String(found ? found.units_available : 0);
  }
  return map;
}

export function StaffDashboardPage() {
  const { user } = useAuth();
  const { toasts, showToast, dismissToast } = useToast();

  const [overview, setOverview] = useState<BankStockOverview | null>(null);
  const [history, setHistory] = useState<StockUpdateLogItem[]>([]);
  const [draftValues, setDraftValues] = useState<Record<BloodGroup, string>>(
    {} as Record<BloodGroup, string>,
  );
  const [fieldErrors, setFieldErrors] = useState<
    Partial<Record<BloodGroup, string>>
  >({});
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!user?.blood_bank_id) return;
    setIsLoading(true);
    setLoadError(null);
    try {
      const [stockData, logData] = await Promise.all([
        staffService.getAssignedBankStock(user.blood_bank_id),
        staffService.getStockHistory(user.blood_bank_id),
      ]);
      setOverview(stockData);
      setHistory(logData);
      setDraftValues(buildDraftMap(stockData));
      setFieldErrors({});
    } catch (err) {
      setLoadError(
        err instanceof Error ? err.message : 'Failed to load bank inventory.',
      );
    } finally {
      setIsLoading(false);
    }
  }, [user?.blood_bank_id]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const hasUnsavedChanges = useMemo(() => {
    if (!overview) return false;
    return overview.stocks.some(
      (row) => draftValues[row.blood_group] !== String(row.units_available),
    );
  }, [overview, draftValues]);

  const handleChangeValue = (group: BloodGroup, rawValue: string) => {
    setDraftValues((prev) => ({ ...prev, [group]: rawValue }));
    if (fieldErrors[group]) {
      setFieldErrors((prev) => {
        const copy = { ...prev };
        delete copy[group];
        return copy;
      });
    }
  };

  const handleCancelChanges = () => {
    if (!overview) return;
    setDraftValues(buildDraftMap(overview));
    setFieldErrors({});
    showToast({
      type: 'info',
      title: 'Changes discarded',
      description: 'Restored unit counts to the last saved values.',
    });
  };

  const validateAll = (): boolean => {
    const nextErrors: Partial<Record<BloodGroup, string>> = {};
    for (const group of BLOOD_GROUPS) {
      const raw = (draftValues[group] ?? '').trim();
      if (raw === '' || !/^\d+$/.test(raw)) {
        nextErrors[group] = 'Enter a whole number (0 or higher).';
        continue;
      }
      const parsed = Number(raw);
      if (!Number.isSafeInteger(parsed) || parsed < 0) {
        nextErrors[group] = 'Quantity cannot be negative.';
      }
    }
    setFieldErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSaveStock = async () => {
    if (!user || !overview) return;
    if (!validateAll()) {
      showToast({
        type: 'error',
        title: 'Invalid stock quantities',
        description: 'Fix highlighted fields before saving.',
      });
      return;
    }

    setIsSaving(true);
    try {
      const payload = BLOOD_GROUPS.map((group) => ({
        blood_group: group,
        units_available: Number(draftValues[group].trim()),
      }));
      const updated = await staffService.updateAssignedBankStock(user, payload);
      const updatedHistory = await staffService.getStockHistory(
        updated.blood_bank.id,
      );
      setOverview(updated);
      setHistory(updatedHistory);
      setDraftValues(buildDraftMap(updated));
      showToast({
        type: 'success',
        title: 'Stock updated successfully',
        description: `Last updated timestamp refreshed (${formatTimestamp(updated.blood_bank.stock_last_updated_at)}).`,
      });
    } catch (err) {
      showToast({
        type: 'error',
        title: 'Failed to save stock',
        description:
          err instanceof Error ? err.message : 'Unexpected error occurred.',
      });
    } finally {
      setIsSaving(false);
    }
  };

  const historyColumns: DataTableColumn<StockUpdateLogItem>[] = [
    {
      key: 'updated_at',
      header: 'Timestamp',
      render: (row) => (
        <span className="whitespace-nowrap text-xs font-medium text-slate-800">
          {formatTimestamp(row.updated_at)}
        </span>
      ),
    },
    {
      key: 'user',
      header: 'Updated By',
      render: (row) => (
        <span className="font-mono text-xs text-slate-700">
          {row.updated_by_username}
        </span>
      ),
    },
    {
      key: 'changes',
      header: 'Recorded Changes',
      render: (row) => {
        const diffs = BLOOD_GROUPS.filter(
          (g) => row.old_values[g] !== row.new_values[g],
        );
        if (diffs.length === 0) {
          return (
            <span className="text-xs text-slate-500">
              Verified all 8 groups (no count changes)
            </span>
          );
        }
        return (
          <div className="flex flex-wrap gap-1.5">
            {diffs.map((g) => (
              <span
                key={g}
                className="inline-flex items-center rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs font-medium text-slate-800"
              >
                {g}: {row.old_values[g]} &rarr; {row.new_values[g]}
              </span>
            ))}
          </div>
        );
      },
    },
  ];

  return (
    <DashboardLayout
      title="Blood Bank Finder"
      subtitle="Staff Inventory Console"
      pageTitle="Staff Stock Management"
      navItems={STAFF_NAV_ITEMS}
    >
      <div className="mx-auto max-w-5xl space-y-6">
        {loadError && <ErrorMessage message={loadError} />}

        {isLoading && <LoadingSkeleton rows={4} variant="table" />}

        {!isLoading && overview && (
          <>
            {/* Assigned Blood Bank Summary Card */}
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-card">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-start gap-3">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600 border border-brand-100">
                    <Building2 className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Assigned Blood Bank
                    </p>
                    <h2 className="text-lg font-bold text-slate-900">
                      {overview.blood_bank.name}
                    </h2>
                    <p className="mt-0.5 text-sm text-slate-600">
                      {overview.blood_bank.address}
                    </p>
                  </div>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-2.5 text-xs">
                  <p className="font-medium text-slate-500">Staff Account</p>
                  <p className="font-mono text-sm font-semibold text-slate-900">
                    {user?.username}
                  </p>
                  <p className="mt-1 flex items-center gap-1 text-slate-600">
                    <Clock className="h-3.5 w-3.5 text-brand-600" aria-hidden="true" />
                    Last updated:{' '}
                    {formatRelativeAge(overview.blood_bank.stock_last_updated_at)}
                  </p>
                </div>
              </div>
            </section>

            {/* Stock Editor */}
            <section className="space-y-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h2 className="text-base font-bold text-slate-900">
                    Blood Group Inventory (All 8 Groups)
                  </h2>
                  <p className="text-xs text-slate-600">
                    Enter non-negative whole unit counts and save all changes together.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2.5">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={!hasUnsavedChanges || isSaving}
                    onClick={handleCancelChanges}
                    leftIcon={<RotateCcw className="h-4 w-4" />}
                  >
                    Cancel Changes
                  </Button>
                  <Button
                    variant="primary"
                    size="sm"
                    isLoading={isSaving}
                    onClick={handleSaveStock}
                    leftIcon={<Save className="h-4 w-4" />}
                  >
                    Save Stock Updates
                  </Button>
                </div>
              </div>

              <StockTable
                stocks={overview.stocks}
                draftValues={draftValues}
                errors={fieldErrors}
                onChangeValue={handleChangeValue}
                disabled={isSaving}
              />
            </section>

            {/* Stock Update History */}
            <section className="space-y-3">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-slate-600" aria-hidden="true" />
                <h2 className="text-base font-bold text-slate-900">
                  Recent Stock Update History
                </h2>
              </div>
              <DataTable
                columns={historyColumns}
                data={history}
                rowKey={(row) => row.id}
                emptyMessage="No stock updates have been recorded yet in this session."
              />
            </section>
          </>
        )}
      </div>

      <ToastNotification toasts={toasts} onDismiss={dismissToast} />
    </DashboardLayout>
  );
}
