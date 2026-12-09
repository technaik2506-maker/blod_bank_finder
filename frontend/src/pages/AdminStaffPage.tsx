import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { CheckCircle2, UserPlus, XCircle } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { DataTable, type DataTableColumn } from '../components/ui/DataTable';
import { ErrorMessage } from '../components/ui/ErrorMessage';
import { Input } from '../components/ui/Input';
import { LoadingSkeleton } from '../components/ui/LoadingSkeleton';
import { Modal } from '../components/ui/Modal';
import { Select } from '../components/ui/Select';
import { ToastNotification } from '../components/ui/ToastNotification';
import { useToast } from '../hooks/useToast';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { adminService } from '../services';
import type { StaffAccount } from '../types/auth';
import type { BloodBank } from '../types/bloodBank';
import { formatTimestamp } from '../utils/formatters';
import { ADMIN_NAV_ITEMS } from './AdminDashboardPage';

export function AdminStaffPage() {
  const { toasts, showToast, dismissToast } = useToast();

  const [staffList, setStaffList] = useState<StaffAccount[]>([]);
  const [banks, setBanks] = useState<BloodBank[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Create staff modal state
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [selectedBankId, setSelectedBankId] = useState('');
  const [formErrors, setFormErrors] = useState<{
    username?: string;
    password?: string;
    blood_bank_id?: string;
  }>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isCreating, setIsCreating] = useState(false);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [staffData, bankData] = await Promise.all([
        adminService.listStaff(),
        adminService.listBloodBanks(),
      ]);
      setStaffList(staffData);
      setBanks(bankData);
      if (bankData.length > 0 && !selectedBankId) {
        setSelectedBankId(String(bankData[0].id));
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Failed to load staff accounts.',
      );
    } finally {
      setIsLoading(false);
    }
  }, [selectedBankId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const validateCreateForm = (): boolean => {
    const next: {
      username?: string;
      password?: string;
      blood_bank_id?: string;
    } = {};
    if (!/^[a-zA-Z0-9_]{3,32}$/.test(username.trim())) {
      next.username =
        'Username must be 3-32 characters (letters, numbers, underscores).';
    }
    if (!password.trim() || password.length < 8 || password.length > 128) {
      next.password = 'Password must be 8-128 non-whitespace characters.';
    }
    if (!selectedBankId) {
      next.blood_bank_id = 'Please select an assigned blood bank.';
    }
    setFormErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleCreateStaff = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitError(null);
    if (!validateCreateForm()) return;

    setIsCreating(true);
    try {
      const created = await adminService.createStaff({
        username: username.trim(),
        password,
        blood_bank_id: Number(selectedBankId),
      });
      setStaffList((prev) => [created, ...prev]);
      setIsModalOpen(false);
      setUsername('');
      setPassword('');
      setFormErrors({});
      showToast({
        type: 'success',
        title: 'Staff account created',
        description: `${created.username} assigned to ${created.blood_bank_name}.`,
      });
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : 'Unable to create staff account.',
      );
    } finally {
      setIsCreating(false);
    }
  };

  const handleToggleStaffStatus = async (staff: StaffAccount) => {
    try {
      const updated = await adminService.updateStaff(staff.id, {
        is_active: !staff.is_active,
      });
      setStaffList((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      );
      showToast({
        type: 'success',
        title: updated.is_active ? 'Staff account activated' : 'Staff account disabled',
        description: `${updated.username} is now ${updated.is_active ? 'active' : 'inactive'}.`,
      });
    } catch (err) {
      showToast({
        type: 'error',
        title: 'Update failed',
        description:
          err instanceof Error ? err.message : 'Could not update staff status.',
      });
    }
  };

  const handleReassignBank = async (staff: StaffAccount, nextBankId: number) => {
    try {
      const updated = await adminService.updateStaff(staff.id, {
        blood_bank_id: nextBankId,
      });
      setStaffList((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      );
      showToast({
        type: 'success',
        title: 'Assigned bank updated',
        description: `${updated.username} is now assigned to ${updated.blood_bank_name}.`,
      });
    } catch (err) {
      showToast({
        type: 'error',
        title: 'Reassignment failed',
        description:
          err instanceof Error ? err.message : 'Could not reassign blood bank.',
      });
    }
  };

  const columns: DataTableColumn<StaffAccount>[] = [
    {
      key: 'username',
      header: 'Username',
      render: (row) => (
        <span className="font-mono text-xs font-semibold text-slate-900">
          {row.username}
        </span>
      ),
    },
    {
      key: 'blood_bank',
      header: 'Assigned Blood Bank',
      render: (row) => (
        <select
          aria-label={`Assigned bank for ${row.username}`}
          value={row.blood_bank_id}
          onChange={(e) => handleReassignBank(row, Number(e.target.value))}
          className="h-9 max-w-xs rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-100"
        >
          {banks.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) =>
        row.is_active ? (
          <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
            Active
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-600">
            <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
            Inactive
          </span>
        ),
    },
    {
      key: 'created_at',
      header: 'Created',
      render: (row) => (
        <span className="whitespace-nowrap text-xs text-slate-500">
          {formatTimestamp(row.created_at)}
        </span>
      ),
    },
    {
      key: 'actions',
      header: 'Access Control',
      render: (row) => (
        <Button
          variant={row.is_active ? 'outline' : 'primary'}
          size="sm"
          onClick={() => handleToggleStaffStatus(row)}
        >
          {row.is_active ? 'Disable Access' : 'Enable Access'}
        </Button>
      ),
    },
  ];

  return (
    <DashboardLayout
      title="Blood Bank Finder"
      subtitle="Administrator Console"
      pageTitle="Staff Account Management"
      navItems={ADMIN_NAV_ITEMS}
    >
      <div className="mx-auto max-w-6xl space-y-6">
        {error && <ErrorMessage message={error} />}

        <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-card sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Registered Staff Accounts
            </h2>
            <p className="text-xs text-slate-600">
              Each staff user is scoped exclusively to one assigned blood bank. No
              public registration exists.
            </p>
          </div>
          <Button
            onClick={() => {
              setSubmitError(null);
              setFormErrors({});
              setIsModalOpen(true);
            }}
            leftIcon={<UserPlus className="h-4 w-4" />}
          >
            Create Staff Account
          </Button>
        </div>

        {isLoading ? (
          <LoadingSkeleton rows={3} variant="table" />
        ) : (
          <DataTable
            columns={columns}
            data={staffList}
            rowKey={(row) => row.id}
            emptyMessage="No staff accounts registered yet."
          />
        )}
      </div>

      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Create Staff Account"
        description="Assign a new staff login to an existing blood bank."
      >
        <form onSubmit={handleCreateStaff} noValidate className="space-y-4">
          {submitError && <ErrorMessage message={submitError} />}

          <Input
            label="Staff Username"
            name="staff_username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="e.g., staff_pune_02"
            error={formErrors.username}
          />

          <Input
            label="Initial Password"
            name="staff_password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Minimum 8 characters"
            error={formErrors.password}
          />

          <Select
            label="Assigned Blood Bank"
            name="blood_bank_id"
            value={selectedBankId}
            onChange={(e) => setSelectedBankId(e.target.value)}
            error={formErrors.blood_bank_id}
            options={banks.map((b) => ({
              value: b.id,
              label: `${b.name}${b.is_active ? '' : ' (Inactive)'}`,
            }))}
          />

          <div className="flex justify-end gap-2.5 border-t border-slate-100 pt-4">
            <Button
              variant="outline"
              onClick={() => setIsModalOpen(false)}
              disabled={isCreating}
            >
              Cancel
            </Button>
            <Button type="submit" isLoading={isCreating}>
              Create Staff
            </Button>
          </div>
        </form>
      </Modal>

      <ToastNotification toasts={toasts} onDismiss={dismissToast} />
    </DashboardLayout>
  );
}
