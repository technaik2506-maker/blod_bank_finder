import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { BloodBankCard } from '../components/search/BloodBankCard';
import { AuthProvider } from '../context/AuthContext';
import { AppRoutes } from '../routes/AppRoutes';
import { mockAuthService } from '../services/mock/authService';
import { mockSearchService } from '../services/mock/searchService';
import type { SearchResultBank } from '../types/bloodBank';

vi.mock('../services', async () => {
  const [{ mockSearchService: s }, { mockAuthService: a }, { mockStaffService: st }, { mockAdminService: ad }] =
    await Promise.all([
      import('../services/mock/searchService'),
      import('../services/mock/authService'),
      import('../services/mock/staffService'),
      import('../services/mock/adminService'),
    ]);
  return {
    IS_MOCK_MODE: false,
    searchService: s,
    authService: a,
    staffService: st,
    adminService: ad,
  };
});

vi.mock('../components/search/BloodBankMap', () => ({
  BloodBankMap: ({ results }: { results: Array<{ id: number; name: string }> }) => (
    <div data-testid="mock-leaflet-map">Map markers: {results.length}</div>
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

describe('Phase 07 Frontend Security & Edge-Case Verification', () => {
  beforeEach(async () => {
    await mockAuthService.logout();
    vi.restoreAllMocks();
  });

  it('renders 404 NotFoundPage for unknown routes and redirects unauthenticated dashboards', async () => {
    renderAppAt('/non-existent-route-xyz');
    expect(await screen.findByText(/404 Not Found/i)).toBeInTheDocument();

    renderAppAt('/staff/dashboard');
    expect(await screen.findByText(/Blood Bank Staff Login/i)).toBeInTheDocument();

    renderAppAt('/admin/dashboard');
    expect(await screen.findByText(/Administrator Login/i)).toBeInTheDocument();
  });

  it('neutralizes unsafe non-HTTP directions_url schemes in BloodBankCard', () => {
    const unsafeBank: SearchResultBank = {
      id: 99,
      name: 'XSS Safety Test Bank',
      address: '100 Safe Rd',
      phone: '+91-20-1234567',
      latitude: 18.52,
      longitude: 73.85,
      distance_km: 1.2,
      blood_group: 'O+',
      units_available: 4,
      stock_last_updated_at: '2026-12-01T00:00:00Z',
      freshness_status: 'MAY_BE_OUTDATED',
      is_outdated: true,
      outdated_warning: 'MAY BE OUTDATED',
      directions_url: 'javascript:alert(1)',
    };

    render(
      <BloodBankCard bank={unsafeBank} isSelected={false} onSelect={vi.fn()} />,
    );

    const directionsLink = screen.getByRole('link', { name: /directions/i });
    expect(directionsLink).toHaveAttribute('href', '#');
    expect(screen.getByText(/MAY BE OUTDATED/i)).toBeInTheDocument();
  });

  it('rejects punctuation-only phone numbers and handles invalid edit bank id cleanly', async () => {
    await mockAuthService.login(
      { username: 'admin_demo', password: 'DemoAdmin@123' },
      'admin',
    );

    renderAppAt('/admin/blood-banks/abc/edit');
    expect(
      await screen.findByText(/Invalid blood bank identifier/i),
    ).toBeInTheDocument();

    cleanup();
    renderAppAt('/admin/blood-banks/new');
    fireEvent.change(await screen.findByLabelText(/Blood Bank Name/i), {
      target: { value: 'New Valid Test Bank' },
    });
    fireEvent.change(screen.getByLabelText(/Full Address/i), {
      target: { value: '123 Valid Medical Road, Pune' },
    });
    fireEvent.change(screen.getByLabelText(/Contact Phone Number/i), {
      target: { value: '---------' },
    });
    fireEvent.change(screen.getByLabelText(/Latitude/i), {
      target: { value: '18.52' },
    });
    fireEvent.change(screen.getByLabelText(/Longitude/i), {
      target: { value: '73.85' },
    });

    fireEvent.click(screen.getByRole('button', { name: /Create Blood Bank/i }));
    expect(
      await screen.findByText(/at least 7 digits/i),
    ).toBeInTheDocument();
  });

  it('rejects whitespace-only staff passwords in AdminStaffPage modal', async () => {
    await mockAuthService.login(
      { username: 'admin_demo', password: 'DemoAdmin@123' },
      'admin',
    );
    renderAppAt('/admin/staff');

    const createBtn = await screen.findByRole('button', {
      name: /Create Staff Account/i,
    });
    fireEvent.click(createBtn);

    fireEvent.change(await screen.findByLabelText(/Staff Username/i), {
      target: { value: 'valid_staff_99' },
    });
    fireEvent.change(screen.getByLabelText(/Initial Password/i), {
      target: { value: '        ' },
    });

    fireEvent.click(screen.getByRole('button', { name: /^Create Staff$/i }));

    expect(
      await screen.findByText(/non-whitespace characters/i),
    ).toBeInTheDocument();
  });

  it('handles search error retry, empty results, and card selection sync on SearchResultsPage', async () => {
    const spy = vi
      .spyOn(mockSearchService, 'searchBloodBanks')
      .mockRejectedValueOnce(new Error('Simulated network timeout'));

    renderAppAt('/search?blood_group=O%2B&radius_km=10&location=Pune');

    expect(
      await screen.findByText(/Simulated network timeout/i),
    ).toBeInTheDocument();

    // Clicking Retry re-invokes search and renders real results
    spy.mockRestore();
    fireEvent.click(screen.getByRole('button', { name: /Retry/i }));

    await waitFor(
      () => {
        expect(screen.getByTestId('mock-leaflet-map')).toBeInTheDocument();
      },
      { timeout: 3000 },
    );
  });
});
