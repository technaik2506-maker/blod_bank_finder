import {
  BLOOD_GROUPS,
  type BankStockOverview,
  type BloodGroup,
  type StockUpdateEntry,
  type StockUpdateLogItem,
} from '../../types/bloodBank';
import type { IStaffService } from '../contracts';
import { mockAuthService } from './authService';
import { mockStore, simulateLatency } from './mockStore';

async function resolveCurrentStaff() {
  const user = await mockAuthService.getCurrentUser();
  if (!user || user.role !== 'staff' || !user.blood_bank_id) {
    throw new Error('Only authenticated staff assigned to a blood bank can access stock.');
  }
  return user;
}

export const mockStaffService: IStaffService = {
  async getAssignedBankStock(): Promise<BankStockOverview> {
    await simulateLatency(200);
    const user = await resolveCurrentStaff();
    const bank = mockStore.bloodBanks.find((b) => b.id === user.blood_bank_id);
    if (!bank) {
      throw new Error('Assigned blood bank not found in mock store.');
    }
    const stocks = (mockStore.bloodStocks[bank.id] || []).map((row) => ({
      ...row,
    }));

    return {
      blood_bank: {
        id: bank.id,
        name: bank.name,
        address: bank.address,
        phone: bank.phone,
        is_active: bank.is_active,
        stock_last_updated_at: bank.stock_last_updated_at,
      },
      stocks,
    };
  },

  async updateAssignedBankStock(
    entries: StockUpdateEntry[],
  ): Promise<BankStockOverview> {
    await simulateLatency(260);
    const user = await resolveCurrentStaff();
    const bank = mockStore.bloodBanks.find((b) => b.id === user.blood_bank_id);
    if (!bank) {
      throw new Error('Assigned blood bank record was not found.');
    }

    if (entries.length !== BLOOD_GROUPS.length) {
      throw new Error('All eight blood groups must be provided.');
    }

    const entryMap = new Map<BloodGroup, number>();
    for (const item of entries) {
      if (
        !Number.isInteger(item.units_available) ||
        item.units_available < 0
      ) {
        throw new Error(
          `Invalid stock quantity for ${item.blood_group}. Units must be a non-negative integer.`,
        );
      }
      entryMap.set(item.blood_group, item.units_available);
    }

    for (const group of BLOOD_GROUPS) {
      if (!entryMap.has(group)) {
        throw new Error(`Missing blood group ${group} in update payload.`);
      }
    }

    const existingRows = mockStore.bloodStocks[bank.id] || [];
    const oldValues = {} as Record<BloodGroup, number>;
    const newValues = {} as Record<BloodGroup, number>;
    const nowIso = new Date().toISOString();

    for (const group of BLOOD_GROUPS) {
      const existing = existingRows.find((r) => r.blood_group === group);
      oldValues[group] = existing ? existing.units_available : 0;
      newValues[group] = entryMap.get(group) ?? 0;
    }

    mockStore.bloodStocks[bank.id] = BLOOD_GROUPS.map((group) => {
      const existing = existingRows.find((r) => r.blood_group === group);
      const nextUnits = newValues[group];
      const changed = !existing || existing.units_available !== nextUnits;
      return {
        blood_group: group,
        units_available: nextUnits,
        updated_at: changed ? nowIso : existing?.updated_at || nowIso,
      };
    });

    bank.stock_last_updated_at = nowIso;
    bank.updated_at = nowIso;

    const newLog: StockUpdateLogItem = {
      id: mockStore.nextLogId++,
      blood_bank_id: bank.id,
      updated_by_user_id: user.id,
      updated_by_username: user.username,
      old_values: oldValues,
      new_values: newValues,
      updated_at: nowIso,
    };
    mockStore.stockLogs.unshift(newLog);

    return {
      blood_bank: {
        id: bank.id,
        name: bank.name,
        address: bank.address,
        phone: bank.phone,
        is_active: bank.is_active,
        stock_last_updated_at: bank.stock_last_updated_at,
      },
      stocks: mockStore.bloodStocks[bank.id].map((r) => ({ ...r })),
    };
  },

  async getStockHistory(limit = 20, offset = 0): Promise<StockUpdateLogItem[]> {
    await simulateLatency(180);
    const user = await resolveCurrentStaff();
    return mockStore.stockLogs
      .filter((log) => log.blood_bank_id === user.blood_bank_id)
      .slice(offset, offset + limit)
      .map((log) => ({
        ...log,
        old_values: { ...log.old_values },
        new_values: { ...log.new_values },
      }));
  },
};
