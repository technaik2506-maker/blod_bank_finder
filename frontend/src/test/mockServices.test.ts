import { describe, expect, it } from 'vitest';
import { mockAdminService } from '../services/mock/adminService';
import { mockAuthService } from '../services/mock/authService';
import { mockSearchService } from '../services/mock/searchService';
import { mockStaffService } from '../services/mock/staffService';
import { BLOOD_GROUPS } from '../types/bloodBank';

describe('mockSearchService', () => {
  it('returns active banks sorted by distance with positive stock and freshness flags', async () => {
    const res = await mockSearchService.searchBloodBanks({
      blood_group: 'O+',
      radius_km: 10,
      location: '411001',
    });

    expect(res.emergency_number).toBe('112');
    expect(res.disclaimer).toContain('Please contact the blood bank directly');
    expect(res.results.length).toBeGreaterThan(0);

    // Ensure sorted ascending by distance_km
    for (let i = 1; i < res.results.length; i++) {
      expect(res.results[i].distance_km).toBeGreaterThanOrEqual(
        res.results[i - 1].distance_km,
      );
    }

    // Ensure inactive bank #6 is never included
    expect(res.results.some((b) => b.id === 6)).toBe(false);

    // Ensure outdated bank #3 (> 24h) shows MAY BE OUTDATED
    const westside = res.results.find((b) => b.id === 3);
    expect(westside).toBeDefined();
    expect(westside?.is_outdated).toBe(true);
    expect(westside?.outdated_warning).toBe('MAY BE OUTDATED');
  });

  it('excludes banks with 0 units for requested blood group', async () => {
    const res = await mockSearchService.searchBloodBanks({
      blood_group: 'AB-',
      radius_km: 25,
      location: 'Pune',
    });

    expect(res.results.every((b) => b.units_available > 0)).toBe(true);
    expect(res.results.some((b) => b.id === 1)).toBe(false); // Civic Care has 0 AB-
  });

  it('throws LOCATION_NOT_FOUND for unknown city/pincode', async () => {
    await expect(
      mockSearchService.searchBloodBanks({
        blood_group: 'A+',
        radius_km: 10,
        location: 'Atlantis99999',
      }),
    ).rejects.toThrow(/No demonstration coordinates matched/);
  });
});

describe('mockStaffService & mockAdminService', () => {
  it('updates staff bank stock, logs history, and reflects in public search', async () => {
    const staffUser = await mockAuthService.login(
      { username: 'staff_civic_01', password: 'DemoStaff@123' },
      'staff',
    );

    const payload = BLOOD_GROUPS.map((group) => ({
      blood_group: group,
      units_available: group === 'AB-' ? 9 : 5,
    }));

    const updated = await mockStaffService.updateAssignedBankStock(
      staffUser,
      payload,
    );
    expect(updated.stocks.find((s) => s.blood_group === 'AB-')?.units_available).toBe(9);

    const history = await mockStaffService.getStockHistory(1);
    expect(history[0].new_values['AB-']).toBe(9);

    // Now Civic Care (#1) should appear in AB- search
    const searchRes = await mockSearchService.searchBloodBanks({
      blood_group: 'AB-',
      radius_km: 10,
      location: 'Pune',
    });
    expect(searchRes.results.some((b) => b.id === 1)).toBe(true);
  });

  it('rejects negative stock values', async () => {
    const staffUser = await mockAuthService.login(
      { username: 'staff_civic_01', password: 'DemoStaff@123' },
      'staff',
    );

    const payload = BLOOD_GROUPS.map((group) => ({
      blood_group: group,
      units_available: group === 'A+' ? -2 : 4,
    }));

    await expect(
      mockStaffService.updateAssignedBankStock(staffUser, payload),
    ).rejects.toThrow(/non-negative integer/);
  });

  it('allows admin to create, deactivate bank, and prevent duplicate staff usernames', async () => {
    const newBank = await mockAdminService.createBloodBank({
      name: 'Test Demo Bank',
      address: '100 Main St, Pune',
      phone: '+91-20-5550999',
      latitude: 18.52,
      longitude: 73.85,
    });
    expect(newBank.is_active).toBe(true);

    const deactivated = await mockAdminService.deactivateBloodBank(newBank.id);
    expect(deactivated.is_active).toBe(false);

    await expect(
      mockAdminService.createStaff({
        username: 'staff_civic_01',
        password: 'StrongPassword@1',
        blood_bank_id: newBank.id,
      }),
    ).rejects.toThrow(/already exists/);
  });
});
