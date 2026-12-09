import type {
  CreateStaffPayload,
  StaffAccount,
  UpdateStaffPayload,
} from '../../types/auth';
import {
  BLOOD_GROUPS,
  type BloodBank,
  type CreateBloodBankPayload,
  type UpdateBloodBankPayload,
} from '../../types/bloodBank';
import type { IAdminService } from '../contracts';
import { mockStore, simulateLatency } from './mockStore';

export const mockAdminService: IAdminService = {
  async listBloodBanks(filters?: {
    search?: string;
    isActive?: boolean | 'all';
  }): Promise<BloodBank[]> {
    await simulateLatency(180);
    const search = filters?.search?.trim().toLowerCase() || '';
    const isActive = filters?.isActive ?? 'all';

    return mockStore.bloodBanks
      .filter((bank) => {
        if (isActive !== 'all' && bank.is_active !== isActive) {
          return false;
        }
        if (search) {
          return (
            bank.name.toLowerCase().includes(search) ||
            bank.address.toLowerCase().includes(search) ||
            bank.phone.toLowerCase().includes(search)
          );
        }
        return true;
      })
      .map((b) => ({ ...b }));
  },

  async getBloodBank(id: number): Promise<BloodBank> {
    await simulateLatency(150);
    const found = mockStore.bloodBanks.find((b) => b.id === id);
    if (!found) {
      throw new Error(`Blood bank #${id} not found.`);
    }
    return { ...found };
  },

  async createBloodBank(payload: CreateBloodBankPayload): Promise<BloodBank> {
    await simulateLatency(240);
    if (payload.latitude < -90 || payload.latitude > 90) {
      throw new Error('Latitude must be between -90 and 90.');
    }
    if (payload.longitude < -180 || payload.longitude > 180) {
      throw new Error('Longitude must be between -180 and 180.');
    }

    const nowIso = new Date().toISOString();
    const newBank: BloodBank = {
      id: mockStore.nextBankId++,
      name: payload.name.trim(),
      address: payload.address.trim(),
      phone: payload.phone.trim(),
      latitude: payload.latitude,
      longitude: payload.longitude,
      is_active: true,
      stock_last_updated_at: null,
      created_at: nowIso,
      updated_at: nowIso,
    };

    mockStore.bloodBanks.unshift(newBank);
    mockStore.bloodStocks[newBank.id] = BLOOD_GROUPS.map((blood_group) => ({
      blood_group,
      units_available: 0,
      updated_at: nowIso,
    }));

    return { ...newBank };
  },

  async updateBloodBank(
    id: number,
    payload: UpdateBloodBankPayload,
  ): Promise<BloodBank> {
    await simulateLatency(220);
    const bank = mockStore.bloodBanks.find((b) => b.id === id);
    if (!bank) {
      throw new Error(`Blood bank #${id} not found.`);
    }
    if (payload.latitude < -90 || payload.latitude > 90) {
      throw new Error('Latitude must be between -90 and 90.');
    }
    if (payload.longitude < -180 || payload.longitude > 180) {
      throw new Error('Longitude must be between -180 and 180.');
    }

    bank.name = payload.name.trim();
    bank.address = payload.address.trim();
    bank.phone = payload.phone.trim();
    bank.latitude = payload.latitude;
    bank.longitude = payload.longitude;
    bank.is_active = payload.is_active;
    bank.updated_at = new Date().toISOString();

    for (const staff of mockStore.staffAccounts) {
      if (staff.blood_bank_id === bank.id) {
        staff.blood_bank_name = bank.name;
      }
    }
    for (const user of mockStore.users) {
      if (user.blood_bank_id === bank.id) {
        user.blood_bank_name = bank.name;
      }
    }

    return { ...bank };
  },

  async deactivateBloodBank(id: number): Promise<BloodBank> {
    await simulateLatency(200);
    const bank = mockStore.bloodBanks.find((b) => b.id === id);
    if (!bank) {
      throw new Error(`Blood bank #${id} not found.`);
    }
    bank.is_active = false;
    bank.updated_at = new Date().toISOString();
    return { ...bank };
  },

  async listStaff(): Promise<StaffAccount[]> {
    await simulateLatency(180);
    return mockStore.staffAccounts.map((s) => ({ ...s }));
  },

  async createStaff(payload: CreateStaffPayload): Promise<StaffAccount> {
    await simulateLatency(240);
    const username = payload.username.trim().toLowerCase();
    if (username.length < 3) {
      throw new Error('Username must be at least 3 characters.');
    }
    if (payload.password.length < 8) {
      throw new Error('Password must be at least 8 characters.');
    }
    const duplicate = mockStore.users.some(
      (u) => u.username.toLowerCase() === username,
    );
    if (duplicate) {
      throw new Error(`Username "${username}" already exists.`);
    }
    const bank = mockStore.bloodBanks.find(
      (b) => b.id === payload.blood_bank_id,
    );
    if (!bank) {
      throw new Error('Selected blood bank does not exist.');
    }

    const newId = mockStore.nextUserId++;
    const nowIso = new Date().toISOString();

    mockStore.users.push({
      id: newId,
      username,
      demoPassword: payload.password,
      role: 'staff',
      blood_bank_id: bank.id,
      blood_bank_name: bank.name,
      is_active: true,
    });

    const staffAccount: StaffAccount = {
      id: newId,
      username,
      role: 'staff',
      blood_bank_id: bank.id,
      blood_bank_name: bank.name,
      is_active: true,
      created_at: nowIso,
    };
    mockStore.staffAccounts.unshift(staffAccount);
    return { ...staffAccount };
  },

  async updateStaff(
    id: number,
    payload: UpdateStaffPayload,
  ): Promise<StaffAccount> {
    await simulateLatency(180);
    const staff = mockStore.staffAccounts.find((s) => s.id === id);
    const user = mockStore.users.find((u) => u.id === id && u.role === 'staff');
    if (!staff || !user) {
      throw new Error(`Staff account #${id} not found.`);
    }

    if (typeof payload.is_active === 'boolean') {
      staff.is_active = payload.is_active;
      user.is_active = payload.is_active;
    }

    if (typeof payload.blood_bank_id === 'number') {
      const bank = mockStore.bloodBanks.find(
        (b) => b.id === payload.blood_bank_id,
      );
      if (!bank) {
        throw new Error('Assigned blood bank not found.');
      }
      staff.blood_bank_id = bank.id;
      staff.blood_bank_name = bank.name;
      user.blood_bank_id = bank.id;
      user.blood_bank_name = bank.name;
    }

    return { ...staff };
  },
};
