import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Save } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { ErrorMessage } from '../components/ui/ErrorMessage';
import { Input } from '../components/ui/Input';
import { LoadingSkeleton } from '../components/ui/LoadingSkeleton';
import { ToastNotification } from '../components/ui/ToastNotification';
import { useToast } from '../hooks/useToast';
import { DashboardLayout } from '../layouts/DashboardLayout';
import { adminService } from '../services';
import { ADMIN_NAV_ITEMS } from './AdminDashboardPage';

interface BankFormErrors {
  name?: string;
  address?: string;
  phone?: string;
  latitude?: string;
  longitude?: string;
}

export function BloodBankFormPage() {
  const { id } = useParams<{ id: string }>();
  const isEditMode = Boolean(id);
  const navigate = useNavigate();
  const { toasts, showToast, dismissToast } = useToast();

  const [name, setName] = useState('');
  const [address, setAddress] = useState('');
  const [phone, setPhone] = useState('');
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');
  const [isActive, setIsActive] = useState(true);

  const [errors, setErrors] = useState<BankFormErrors>({});
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(isEditMode);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (!isEditMode || !id) return;
    const parsedId = Number(id);
    if (!Number.isInteger(parsedId) || parsedId <= 0) {
      setLoadError('Invalid blood bank identifier.');
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setLoadError(null);
    adminService
      .getBloodBank(parsedId)
      .then((bank) => {
        setName(bank.name);
        setAddress(bank.address);
        setPhone(bank.phone);
        setLatitude(String(bank.latitude));
        setLongitude(String(bank.longitude));
        setIsActive(bank.is_active);
      })
      .catch((err) => {
        setLoadError(
          err instanceof Error ? err.message : 'Unable to load blood bank.',
        );
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, [id, isEditMode]);

  const validate = (): boolean => {
    const next: BankFormErrors = {};
    if (name.trim().length < 3) {
      next.name = 'Blood bank name must be at least 3 characters.';
    }
    if (address.trim().length < 8) {
      next.address = 'Please enter the complete street address.';
    }
    const cleanedPhone = phone.trim();
    const digitCount = (cleanedPhone.match(/\d/g) || []).length;
    if (!/^[+\d\s()-]{7,20}$/.test(cleanedPhone) || digitCount < 7) {
      next.phone = 'Enter a valid contact phone number (7-20 characters, at least 7 digits).';
    }
    const latNum = Number(latitude);
    if (latitude.trim() === '' || Number.isNaN(latNum) || latNum < -90 || latNum > 90) {
      next.latitude = 'Latitude must be a number between -90 and 90.';
    }
    const lngNum = Number(longitude);
    if (longitude.trim() === '' || Number.isNaN(lngNum) || lngNum < -180 || lngNum > 180) {
      next.longitude = 'Longitude must be a number between -180 and 180.';
    }

    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitError(null);
    if (!validate()) return;

    setIsSaving(true);
    try {
      if (isEditMode && id) {
        await adminService.updateBloodBank(Number(id), {
          name: name.trim(),
          address: address.trim(),
          phone: phone.trim(),
          latitude: Number(latitude),
          longitude: Number(longitude),
          is_active: isActive,
        });
        showToast({
          type: 'success',
          title: 'Blood bank updated',
          description: 'Facility details have been saved.',
        });
      } else {
        await adminService.createBloodBank({
          name: name.trim(),
          address: address.trim(),
          phone: phone.trim(),
          latitude: Number(latitude),
          longitude: Number(longitude),
        });
        showToast({
          type: 'success',
          title: 'Blood bank registered',
          description: 'Initialized with 0 units across all 8 blood groups.',
        });
      }
      navigate('/admin/dashboard');
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : 'Unable to save blood bank.',
      );
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <DashboardLayout
      title="Blood Bank Finder"
      subtitle="Administrator Console"
      pageTitle={isEditMode ? 'Edit Blood Bank' : 'Register New Blood Bank'}
      navItems={ADMIN_NAV_ITEMS}
    >
      <div className="mx-auto max-w-2xl space-y-5">
        <Link
          to="/admin/dashboard"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-brand-600"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to Blood Banks
        </Link>

        {loadError && <ErrorMessage message={loadError} />}

        {isLoading ? (
          <LoadingSkeleton rows={3} variant="cards" />
        ) : (
          !loadError && (
            <form
              onSubmit={handleSubmit}
              noValidate
              className="rounded-xl border border-slate-200 bg-white p-6 shadow-card space-y-5"
            >
              <div className="border-b border-slate-100 pb-4">
                <h2 className="text-lg font-bold text-slate-900">
                  {isEditMode ? 'Update Facility Details' : 'Blood Bank Details'}
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  Coordinates are verified by administrators for accurate Haversine
                  distance calculations.
                </p>
              </div>

              {submitError && <ErrorMessage message={submitError} />}

              <Input
                label="Blood Bank Name"
                name="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Sahyadri Blood Centre"
                error={errors.name}
              />

              <div>
                <label
                  htmlFor="bank-address"
                  className="mb-1.5 block text-sm font-medium text-slate-800"
                >
                  Full Address
                </label>
                <textarea
                  id="bank-address"
                  name="address"
                  rows={3}
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="Street, Area, City, State, Pincode"
                  className={`w-full rounded-lg border bg-white p-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 ${
                    errors.address
                      ? 'border-red-500 focus:border-red-500 focus:ring-red-200'
                      : 'border-slate-300 focus:border-brand-600 focus:ring-brand-100'
                  }`}
                />
                {errors.address && (
                  <p className="mt-1 text-xs font-medium text-red-600">
                    {errors.address}
                  </p>
                )}
              </div>

              <Input
                label="Contact Phone Number"
                name="phone"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="e.g., +91-20-5550199"
                error={errors.phone}
              />

              <div className="grid gap-4 sm:grid-cols-2">
                <Input
                  label="Latitude (-90 to 90)"
                  name="latitude"
                  type="number"
                  step="any"
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                  placeholder="e.g., 18.5204"
                  error={errors.latitude}
                />

                <Input
                  label="Longitude (-180 to 180)"
                  name="longitude"
                  type="number"
                  step="any"
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                  placeholder="e.g., 73.8567"
                  error={errors.longitude}
                />
              </div>

              {isEditMode && (
                <label className="flex items-center gap-2.5 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-800">
                  <input
                    type="checkbox"
                    checked={isActive}
                    onChange={(e) => setIsActive(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300 text-brand-600 focus:ring-brand-500"
                  />
                  <span>
                    Active facility (visible in public search when stock &gt; 0)
                  </span>
                </label>
              )}

              <div className="flex flex-wrap justify-end gap-3 border-t border-slate-100 pt-4">
                <Button
                  variant="outline"
                  onClick={() => navigate('/admin/dashboard')}
                  disabled={isSaving}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  isLoading={isSaving}
                  leftIcon={<Save className="h-4 w-4" />}
                >
                  {isEditMode ? 'Save Changes' : 'Create Blood Bank'}
                </Button>
              </div>
            </form>
          )
        )}
      </div>

      <ToastNotification toasts={toasts} onDismiss={dismissToast} />
    </DashboardLayout>
  );
}
