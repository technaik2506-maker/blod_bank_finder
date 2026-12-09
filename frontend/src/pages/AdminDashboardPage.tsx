import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Building2,
  CheckCircle2,
  LayoutDashboard,
  Pencil,
  Plus,
  Search,
  ShieldOff,
  Users,
  XCircle,
} from 'lucide-react';
import type { SidebarNavItem } from '../components/layout/DashboardSidebar';
import { Button } from '../components/ui/Button';
import { ConfirmationDialog } from '../components/ui/ConfirmationDialog';
import { DataTable, type DataTableColumn } from '../components/ui/DataTable';
import { ErrorMessage } from '../components/ui/ErrorMessage';
import { LoadingSkeleton } from '../components/ui/LoadingSkeleton';
import { StatCard } from '../components/ui/StatCard';
import { ToastNotification } from '../components/ui/ToastNotification';
import { useToast } from '../hooks/useToast';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { adminService } from '../services';
import type { BloodBank } from '../types/bloodBank';
import { formatTimestamp } from '../utils/formatters';

export const ADMIN_NAV_ITEMS: SidebarNavItem[] = [
  {
    label: 'Blood Banks',
    to: '/admin/dashboard',
    icon: <LayoutDashboard className="h-4 w-4" aria-hidden="true" />,
    end: true,
  },
  {
    label: 'Add Blood Bank',
    to: '/admin/blood-banks/new',
    icon: <Plus className="h-4 w-4" aria-hidden="true" />,
  },
  {
    label: 'Staff Management',
    to: '/admin/staff',
    icon: <Users className="h-4 w-4" aria-hidden="true" />,
  },
];

export function AdminDashboardPage() {
  const navigate = useNavigate();
  const { toasts, showToast, dismissToast } = useToast();

  const [banks, setBanks] = useState<BloodBank[]>([]);
  const [staffCount, setStaffCount] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>('all');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [bankToDeactivate, setBankToDeactivate] = useState<BloodBank | null>(null);
  const [isDeactivating, setIsDeactivating] = useState(false);

  const loadDashboard = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [allBanks, allStaff] = await Promise.all([
        adminService.listBloodBanks(),
        adminService.listStaff(),
      ]);
      setBanks(allBanks);
      setStaffCount(allStaff.length);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to load admin overview.',
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const stats = useMemo(() => {
    const active = banks.filter((b) => b.is_active).length;
    const inactive = banks.length - active;
    return {
      total: banks.length,
      active,
      inactive,
      staff: staffCount,
    };
  }, [banks, staffCount]);

  const filteredBanks = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return banks.filter((bank) => {
      if (statusFilter === 'active' && !bank.is_active) return false;
      if (statusFilter === 'inactive' && bank.is_active) return false;
      if (!q) return true;
      return (
        bank.name.toLowerCase().includes(q) ||
        bank.address.toLowerCase().includes(q) ||
        bank.phone.toLowerCase().includes(q)
      );
    });
  }, [banks, searchQuery, statusFilter]);

  const handleConfirmDeactivate = async () => {
    if (!bankToDeactivate) return;
    setIsDeactivating(true);
    try {
      const updated = await adminService.deactivateBloodBank(bankToDeactivate.id);
      setBanks((prev) =>
        prev.map((b) => (b.id === updated.id ? updated : b)),
      );
      showToast({
        type: 'success',
        title: 'Blood bank deactivated',
        description: `${updated.name} is now excluded from public search results.`,
      });
      setBankToDeactivate(null);
    } catch (err) {
      showToast({
        type: 'error',
        title: 'Deactivation failed',
        description:
          err instanceof Error ? err.message : 'Unexpected error occurred.',
      });
    } finally {
      setIsDeactivating(false);
    }
  };

  const columns: DataTableColumn<BloodBank>[] = [
    {
      key: 'name',
      header: 'Blood Bank',
      render: (row) => (
        <div>
          <p className="font-semibold text-slate-900">{row.name}</p>
          <p className="mt-0.5 text-xs text-slate-500">
            Last stock update: {formatTimestamp(row.stock_last_updated_at)}
          </p>
        </div>
      ),
    },
    {
      key: 'address',
      header: 'Address',
      render: (row) => (
        <span className="block max-w-xs text-xs leading-relaxed text-slate-600">
          {row.address}
        </span>
      ),
    },
    {
      key: 'phone',
      header: 'Phone',
      render: (row) => (
        <span className="whitespace-nowrap font-mono text-xs text-slate-700">
          {row.phone}
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) =>
        row.is_active ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 border border-emerald-200">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
            Active
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-600 border border-slate-200">
            <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
            Inactive
          </span>
        ),
    },
    {
      key: 'actions',
      header: 'Actions',
      render: (row) => (
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate(`/admin/blood-banks/${row.id}/edit`)}
            leftIcon={<Pencil className="h-3.5 w-3.5" />}
          >
            Edit
          </Button>
          {row.is_active && (
            <Button
              variant="danger"
              size="sm"
              onClick={() => setBankToDeactivate(row)}
              leftIcon={<ShieldOff className="h-3.5 w-3.5" />}
            >
              Deactivate
            </Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <DashboardLayout
      title="Blood Bank Finder"
      subtitle="Administrator Console"
      pageTitle="Admin Overview & Blood Banks"
      navItems={ADMIN_NAV_ITEMS}
    >
      <div className="mx-auto max-w-6xl space-y-6">
        {error && <ErrorMessage message={error} />}

        {/* Overview KPIs */}
        <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            label="Total Blood Banks"
            value={stats.total}
            icon={<Building2 className="h-5 w-5" />}
            tone="brand"
          />
          <StatCard
            label="Active Banks"
            value={stats.active}
            icon={<CheckCircle2 className="h-5 w-5" />}
            tone="success"
          />
          <StatCard
            label="Inactive Banks"
            value={stats.inactive}
            icon={<XCircle className="h-5 w-5" />}
            tone="danger"
          />
          <StatCard
            label="Total Staff Accounts"
            value={stats.staff}
            icon={<Users className="h-5 w-5" />}
          />
        </section>

        {/* Controls Bar */}
        <section className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-card sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1 max-w-md">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
                aria-hidden="true"
              />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search banks by name, address, or phone..."
                aria-label="Search blood banks"
                className="h-10 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
              />
            </div>

            <select
              value={statusFilter}
              onChange={(e) =>
                setStatusFilter(e.target.value as 'all' | 'active' | 'inactive')
              }
              aria-label="Filter by status"
              className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
            >
              <option value="all">All Statuses</option>
              <option value="active">Active Only</option>
              <option value="inactive">Inactive Only</option>
            </select>
          </div>

          <Link to="/admin/blood-banks/new">
            <Button leftIcon={<Plus className="h-4 w-4" />}>
              Add Blood Bank
            </Button>
          </Link>
        </section>

        {isLoading ? (
          <LoadingSkeleton rows={4} variant="table" />
        ) : (
          <DataTable
            columns={columns}
            data={filteredBanks}
            rowKey={(row) => row.id}
            emptyMessage="No blood banks match your current search or filter."
          />
        )}
      </div>

      <ConfirmationDialog
        isOpen={Boolean(bankToDeactivate)}
        onClose={() => setBankToDeactivate(null)}
        onConfirm={handleConfirmDeactivate}
        isConfirming={isDeactivating}
        title="Deactivate Blood Bank"
        message={
          bankToDeactivate
            ? `Are you sure you want to deactivate "${bankToDeactivate.name}"? Deactivated banks will immediately stop appearing in public searches, while historical records remain preserved.`
            : ''
        }
        confirmLabel="Deactivate Bank"
      />

      <ToastNotification toasts={toasts} onDismiss={dismissToast} />
    </DashboardLayout>
  );
}
