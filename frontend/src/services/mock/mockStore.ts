import { INITIAL_MOCK_BLOOD_BANKS } from '../../mocks/bloodBanks';
import {
  INITIAL_MOCK_BLOOD_STOCK,
  INITIAL_MOCK_STOCK_LOGS,
} from '../../mocks/bloodStock';
import {
  INITIAL_MOCK_STAFF_ACCOUNTS,
  INITIAL_MOCK_USERS,
  type MockDemoUserRecord,
} from '../../mocks/users';
import type { StaffAccount } from '../../types/auth';
import type {
  BloodBank,
  BloodStockItem,
  StockUpdateLogItem,
} from '../../types/bloodBank';

export interface MockDatabaseState {
  bloodBanks: BloodBank[];
  bloodStocks: Record<number, BloodStockItem[]>;
  stockLogs: StockUpdateLogItem[];
  users: MockDemoUserRecord[];
  staffAccounts: StaffAccount[];
  nextBankId: number;
  nextUserId: number;
  nextLogId: number;
}

function cloneInitialState(): MockDatabaseState {
  return {
    bloodBanks: INITIAL_MOCK_BLOOD_BANKS.map((b) => ({ ...b })),
    bloodStocks: Object.fromEntries(
      Object.entries(INITIAL_MOCK_BLOOD_STOCK).map(([bankId, rows]) => [
        Number(bankId),
        rows.map((r) => ({ ...r })),
      ]),
    ),
    stockLogs: INITIAL_MOCK_STOCK_LOGS.map((log) => ({
      ...log,
      old_values: { ...log.old_values },
      new_values: { ...log.new_values },
    })),
    users: INITIAL_MOCK_USERS.map((u) => ({ ...u })),
    staffAccounts: INITIAL_MOCK_STAFF_ACCOUNTS.map((s) => ({ ...s })),
    nextBankId: 9,
    nextUserId: 5,
    nextLogId: 102,
  };
}

export let mockStore: MockDatabaseState = cloneInitialState();

export function resetMockStore(): void {
  mockStore = cloneInitialState();
}

export function simulateLatency(ms = 220): Promise<void> {
  if (import.meta.env.MODE === 'test') {
    return Promise.resolve();
  }
  return new Promise((resolve) => setTimeout(resolve, ms));
}
