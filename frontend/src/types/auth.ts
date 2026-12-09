export type UserRole = 'staff' | 'admin';

export interface AuthUser {
  id: number;
  username: string;
  role: UserRole;
  blood_bank_id: number | null;
  blood_bank_name: string | null;
  is_active: boolean;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export interface StaffAccount {
  id: number;
  username: string;
  role: 'staff';
  blood_bank_id: number;
  blood_bank_name: string;
  is_active: boolean;
  created_at: string;
}

export interface CreateStaffPayload {
  username: string;
  password: string;
  blood_bank_id: number;
}

export interface UpdateStaffPayload {
  is_active?: boolean;
  blood_bank_id?: number;
}
