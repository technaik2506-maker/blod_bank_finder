import { useState, type FormEvent, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Eye, EyeOff, Info, ShieldCheck } from 'lucide-react';
import { IS_MOCK_MODE } from '../../services';
import { Button } from '../ui/Button';
import { ErrorMessage } from '../ui/ErrorMessage';
import { Input } from '../ui/Input';

interface DemoCredentialHint {
  label: string;
  username: string;
  password: string;
}

interface LoginFormCardProps {
  title: string;
  subtitle: string;
  badgeText: string;
  icon: ReactNode;
  alternatePortalLabel: string;
  alternatePortalTo: string;
  demoCredentials?: DemoCredentialHint[];
  onSubmit: (username: string, password: string) => Promise<void>;
}

export function LoginFormCard({
  title,
  subtitle,
  badgeText,
  icon,
  alternatePortalLabel,
  alternatePortalTo,
  demoCredentials,
  onSubmit,
}: LoginFormCardProps) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<{
    username?: string;
    password?: string;
  }>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const validate = (): boolean => {
    const nextErrors: { username?: string; password?: string } = {};
    if (username.trim().length < 3) {
      nextErrors.username = 'Please enter a valid username (at least 3 characters).';
    }
    if (password.length < 6) {
      nextErrors.password = 'Please enter your password (at least 6 characters).';
    }
    setFieldErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitError(null);
    if (!validate()) return;

    setIsSubmitting(true);
    try {
      await onSubmit(username.trim(), password);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : 'Unable to sign in. Please try again.',
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-md py-10 px-4 sm:py-14">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-elevated sm:p-8">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600 border border-brand-100">
            {icon}
          </div>
          <div>
            <span className="inline-block rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-slate-700">
              {badgeText}
            </span>
            <h1 className="mt-1 text-xl font-bold text-slate-900">{title}</h1>
          </div>
        </div>

        <p className="mt-3 text-sm text-slate-600">{subtitle}</p>

        {IS_MOCK_MODE ? (
          <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
            <p>
              <strong>Development Mock Mode Enabled:</strong>{' '}
              <code>VITE_USE_MOCK_DATA=true</code> is active. Authentication is using
              local mock accounts rather than the FastAPI backend.
            </p>
          </div>
        ) : (
          <div className="mt-4 flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" aria-hidden="true" />
            <p>
              <strong>Authorized Access Only:</strong> Credentials are verified against
              the server with role-based access control.
            </p>
          </div>
        )}

        {submitError && (
          <div className="mt-4">
            <ErrorMessage title="Sign-in failed" message={submitError} />
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-4">
          <Input
            label="Username"
            name="username"
            autoComplete="username"
            value={username}
            onChange={(e) => {
              setUsername(e.target.value);
              if (fieldErrors.username) {
                setFieldErrors((prev) => ({ ...prev, username: undefined }));
              }
            }}
            placeholder="Enter your username"
            error={fieldErrors.username}
          />

          <Input
            label="Password"
            name="password"
            type={showPassword ? 'text' : 'password'}
            autoComplete="current-password"
            value={password}
            onChange={(e) => {
              setPassword(e.target.value);
              if (fieldErrors.password) {
                setFieldErrors((prev) => ({ ...prev, password: undefined }));
              }
            }}
            placeholder="Enter your password"
            error={fieldErrors.password}
            rightAdornment={
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                {showPassword ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            }
          />

          <Button
            type="submit"
            size="lg"
            isLoading={isSubmitting}
            className="w-full"
          >
            Sign In
          </Button>
        </form>

        {IS_MOCK_MODE && demoCredentials && demoCredentials.length > 0 && (
          <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
            <div className="flex items-center gap-1.5 font-semibold text-slate-800">
              <Info className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
              <span>Demo Test Accounts (Click to populate)</span>
            </div>
            <div className="mt-2 space-y-1.5">
              {demoCredentials.map((cred) => (
                <button
                  key={cred.username}
                  type="button"
                  onClick={() => {
                    setUsername(cred.username);
                    setPassword(cred.password);
                    setFieldErrors({});
                    setSubmitError(null);
                  }}
                  className="flex w-full items-center justify-between rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-left hover:border-brand-300 hover:bg-brand-50/40"
                >
                  <span className="font-medium text-slate-800">{cred.label}</span>
                  <span className="font-mono text-[11px] text-slate-500">
                    {cred.username}
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 text-xs">
          <Link to="/" className="font-medium text-slate-600 hover:text-brand-600">
            &larr; Back to Public Search
          </Link>
          <Link
            to={alternatePortalTo}
            className="font-semibold text-brand-600 hover:text-brand-700"
          >
            {alternatePortalLabel}
          </Link>
        </div>
      </div>
    </div>
  );
}
