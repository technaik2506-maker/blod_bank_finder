import type { AuthUser, StaffAccount } from '../types/auth';

export interface MockDemoUserRecord extends AuthUser {
  /** Demo-only password for local frontend testing. Never used in production. */
  demoPassword: string;
}

const now = Date.now();
const daysAgo = (d: number) => new Date(now - d * 24 * 60 * 60 * 1000).toISOString();

export const INITIAL_MOCK_USERS: MockDemoUserRecord[] = [
  {
    id: 1,
    username: 'admin_demo',
    demoPassword: 'DemoAdmin@123',
    role: 'admin',
    blood_bank_id: null,
    blood_bank_name: null,
    is_active: true,
  },
  {
    id: 2,
    username: 'staff_civic_01',
    demoPassword: 'DemoStaff@123',
    role: 'staff',
    blood_bank_id: 1,
    blood_bank_name: 'Civic Care Central Blood Bank (Demo)',
    is_active: true,
  },
  {
    id: 3,
    username: 'staff_mercy_01',
    demoPassword: 'DemoStaff@123',
    role: 'staff',
    blood_bank_id: 2,
    blood_bank_name: 'Mercy Cross Regional Blood Centre (Demo)',
    is_active: true,
  },
  {
    id: 4,
    username: 'staff_westside_01',
    demoPassword: 'DemoStaff@123',
    role: 'staff',
    blood_bank_id: 3,
    blood_bank_name: 'Westside Community Blood Bank (Demo)',
    is_active: false,
  },
];

export const INITIAL_MOCK_STAFF_ACCOUNTS: StaffAccount[] = [
  {
    id: 2,
    username: 'staff_civic_01',
    role: 'staff',
    blood_bank_id: 1,
    blood_bank_name: 'Civic Care Central Blood Bank (Demo)',
    is_active: true,
    created_at: daysAgo(30),
  },
  {
    id: 3,
    username: 'staff_mercy_01',
    role: 'staff',
    blood_bank_id: 2,
    blood_bank_name: 'Mercy Cross Regional Blood Centre (Demo)',
    is_active: true,
    created_at: daysAgo(25),
  },
  {
    id: 4,
    username: 'staff_westside_01',
    role: 'staff',
    blood_bank_id: 3,
    blood_bank_name: 'Westside Community Blood Bank (Demo)',
    is_active: false,
    created_at: daysAgo(15),
  },
];
