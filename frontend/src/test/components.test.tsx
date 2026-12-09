import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { AppRoutes } from '../routes/AppRoutes';

// Bind UI component suite to isolated mock services instead of live HTTP
vi.mock('../services', async () => {
  const [{ mockSearchService }, { mockAuthService }, { mockStaffService }, { mockAdminService }] =
    await Promise.all([
      import('../services/mock/searchService'),
      import('../services/mock/authService'),
      import('../services/mock/staffService'),
      import('../services/mock/adminService'),
    ]);
  return {
    IS_MOCK_MODE: true,
    searchService: mockSearchService,
    authService: mockAuthService,
    staffService: mockStaffService,
    adminService: mockAdminService,
  };
});

// Lightweight mock for Leaflet map in jsdom environment
vi.mock('../components/search/BloodBankMap', () => ({
  BloodBankMap: ({
    results,
  }: {
    results: Array<{ id: number; name: string }>;
  }) => (
    <div data-testid="mock-leaflet-map">
      Map showing {results.length} blood banks
    </div>
  ),
}));

function renderAppAt(initialPath: string) {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  );
}

describe('Blood Bank Finder Frontend Flows', () => {
  it('validates empty location on landing page and navigates on valid search', async () => {
    renderAppAt('/');

    const submitBtn = screen.getByRole('button', { name: /find blood banks/i });
    fireEvent.click(submitBtn);

    expect(
      await screen.findByText(/please enter a city or pincode/i),
    ).toBeInTheDocument();

    const locationInput = screen.getByPlaceholderText(/enter city or pincode/i);
    fireEvent.change(locationInput, { target: { value: 'Pune' } });
    fireEvent.click(submitBtn);

    expect(
      await screen.findByText(/matching blood banks/i, undefined, { timeout: 3000 }),
    ).toBeInTheDocument();
    expect(screen.getByTestId('mock-leaflet-map')).toBeInTheDocument();
    expect(screen.getAllByText(/emergency: 112/i).length).toBeGreaterThan(0);
  });

  it('authenticates demo staff and allows updating stock', async () => {
    renderAppAt('/staff/login');

    fireEvent.change(await screen.findByLabelText(/^username$/i), {
      target: { value: 'staff_civic_01' },
    });
    fireEvent.change(screen.getByLabelText(/^password$/i), {
      target: { value: 'DemoStaff@123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByText(/Civic Care Central Blood Bank/i),
    ).toBeInTheDocument();

    const abMinusInput = await screen.findByLabelText(/units available for AB-/i);
    fireEvent.change(abMinusInput, { target: { value: '7' } });

    const saveBtn = screen.getByRole('button', { name: /save stock updates/i });
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(screen.getByText(/stock updated successfully/i)).toBeInTheDocument();
    });
  });

  it('authenticates demo admin, navigates to add blood bank and staff management', async () => {
    renderAppAt('/admin/login');

    fireEvent.change(await screen.findByLabelText(/^username$/i), {
      target: { value: 'admin_demo' },
    });
    fireEvent.change(screen.getByLabelText(/^password$/i), {
      target: { value: 'DemoAdmin@123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByText(/Total Blood Banks/i),
    ).toBeInTheDocument();

    const deactivateButtons = await screen.findAllByRole('button', {
      name: /deactivate/i,
    });
    fireEvent.click(deactivateButtons[0]);

    expect(await screen.findByRole('dialog')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /cancel/i }));

    // Navigate to Staff Management
    fireEvent.click(screen.getByRole('link', { name: /staff management/i }));
    expect(
      await screen.findByText(/Registered Staff Accounts/i),
    ).toBeInTheDocument();

    // Navigate to Add Blood Bank form
    fireEvent.click(screen.getByRole('link', { name: /add blood bank/i }));
    expect(
      await screen.findByText(/Register New Blood Bank/i),
    ).toBeInTheDocument();
  });

  it('blocks staff user from entering admin routes with 403 unauthorized notice', async () => {
    renderAppAt('/staff/login');

    fireEvent.change(await screen.findByLabelText(/^username$/i), {
      target: { value: 'staff_civic_01' },
    });
    fireEvent.change(screen.getByLabelText(/^password$/i), {
      target: { value: 'DemoStaff@123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByText(/Civic Care Central Blood Bank/i),
    ).toBeInTheDocument();

    // Now render /admin/dashboard in an authenticated staff context? Same module auth state:
    // Re-render at /admin/dashboard while mockAuthService still holds staff session
    renderAppAt('/admin/dashboard');
    expect(await screen.findByText(/Access Restricted \(403\)/i)).toBeInTheDocument();
  });
});
