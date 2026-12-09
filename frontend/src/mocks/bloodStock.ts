import { BLOOD_GROUPS, type BloodGroup, type BloodStockItem, type StockUpdateLogItem } from '../types/bloodBank';

const now = Date.now();
const hoursAgo = (h: number) => new Date(now - h * 60 * 60 * 1000).toISOString();

function makeStockRows(
  quantities: Record<BloodGroup, number>,
  updatedAt: string,
): BloodStockItem[] {
  return BLOOD_GROUPS.map((blood_group) => ({
    blood_group,
    units_available: quantities[blood_group],
    updated_at: updatedAt,
  }));
}

export const INITIAL_MOCK_BLOOD_STOCK: Record<number, BloodStockItem[]> = {
  1: makeStockRows(
    { 'A+': 14, 'A-': 3, 'B+': 18, 'B-': 2, 'AB+': 6, 'AB-': 0, 'O+': 22, 'O-': 4 },
    hoursAgo(2),
  ),
  2: makeStockRows(
    { 'A+': 8, 'A-': 0, 'B+': 11, 'B-': 4, 'AB+': 5, 'AB-': 2, 'O+': 9, 'O-': 1 },
    hoursAgo(6),
  ),
  3: makeStockRows(
    { 'A+': 5, 'A-': 2, 'B+': 0, 'B-': 1, 'AB+': 3, 'AB-': 1, 'O+': 7, 'O-': 0 },
    hoursAgo(30),
  ),
  4: makeStockRows(
    { 'A+': 12, 'A-': 4, 'B+': 9, 'B-': 0, 'AB+': 2, 'AB-': 1, 'O+': 16, 'O-': 5 },
    hoursAgo(1),
  ),
  5: makeStockRows(
    { 'A+': 4, 'A-': 1, 'B+': 6, 'B-': 2, 'AB+': 0, 'AB-': 0, 'O+': 11, 'O-': 2 },
    hoursAgo(42),
  ),
  6: makeStockRows(
    { 'A+': 9, 'A-': 3, 'B+': 7, 'B-': 1, 'AB+': 2, 'AB-': 1, 'O+': 10, 'O-': 2 },
    hoursAgo(5),
  ),
  7: makeStockRows(
    { 'A+': 15, 'A-': 5, 'B+': 20, 'B-': 3, 'AB+': 7, 'AB-': 2, 'O+': 24, 'O-': 6 },
    hoursAgo(3),
  ),
  8: makeStockRows(
    { 'A+': 6, 'A-': 0, 'B+': 8, 'B-': 2, 'AB+': 4, 'AB-': 0, 'O+': 10, 'O-': 1 },
    hoursAgo(27),
  ),
};

export const INITIAL_MOCK_STOCK_LOGS: StockUpdateLogItem[] = [
  {
    id: 101,
    blood_bank_id: 1,
    updated_by_user_id: 2,
    updated_by_username: 'staff_civic_01',
    old_values: { 'A+': 12, 'A-': 3, 'B+': 18, 'B-': 2, 'AB+': 6, 'AB-': 1, 'O+': 20, 'O-': 4 },
    new_values: { 'A+': 14, 'A-': 3, 'B+': 18, 'B-': 2, 'AB+': 6, 'AB-': 0, 'O+': 22, 'O-': 4 },
    updated_at: hoursAgo(2),
  },
  {
    id: 100,
    blood_bank_id: 1,
    updated_by_user_id: 2,
    updated_by_username: 'staff_civic_01',
    old_values: { 'A+': 10, 'A-': 4, 'B+': 15, 'B-': 2, 'AB+': 5, 'AB-': 1, 'O+': 19, 'O-': 3 },
    new_values: { 'A+': 12, 'A-': 3, 'B+': 18, 'B-': 2, 'AB+': 6, 'AB-': 1, 'O+': 20, 'O-': 4 },
    updated_at: hoursAgo(18),
  },
];
