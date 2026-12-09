import type { AuthUser, LoginPayload, UserRole } from '../../types/auth';
import type { IAuthService } from '../contracts';
import { mockStore, simulateLatency } from './mockStore';

const DEMO_SESSION_KEY = 'bbf_demo_session_user_id';

function readStoredUserId(): number | null {
  try {
    const raw = window.sessionStorage.getItem(DEMO_SESSION_KEY);
    if (!raw) return null;
    const parsed = Number(raw);
    return Number.isInteger(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

function writeStoredUserId(userId: number | null): void {
  try {
    if (userId === null) {
      window.sessionStorage.removeItem(DEMO_SESSION_KEY);
    } else {
      window.sessionStorage.setItem(DEMO_SESSION_KEY, String(userId));
    }
  } catch {
    // Ignore storage unavailability in restricted contexts
  }
}

function toSanitizedUser(record: (typeof mockStore.users)[number]): AuthUser {
  const bank = record.blood_bank_id
    ? mockStore.bloodBanks.find((b) => b.id === record.blood_bank_id)
    : null;
  return {
    id: record.id,
    username: record.username,
    role: record.role,
    blood_bank_id: record.blood_bank_id,
    blood_bank_name: bank ? bank.name : record.blood_bank_name,
    is_active: record.is_active,
  };
}

export const mockAuthService: IAuthService = {
  async login(payload: LoginPayload, expectedRole?: UserRole): Promise<AuthUser> {
    await simulateLatency(240);
    const normalizedUsername = payload.username.trim().toLowerCase();
    const userRecord = mockStore.users.find(
      (u) => u.username.toLowerCase() === normalizedUsername,
    );

    if (!userRecord || userRecord.demoPassword !== payload.password) {
      throw new Error('Invalid username or password.');
    }

    if (!userRecord.is_active) {
      throw new Error(
        'This demonstration account is currently inactive. Contact an administrator.',
      );
    }

    if (expectedRole && userRecord.role !== expectedRole) {
      throw new Error(
        expectedRole === 'admin'
          ? 'This login portal is for administrators only. Staff members should use Staff Login.'
          : 'This login portal is for blood bank staff only. Administrators should use Admin Login.',
      );
    }

    writeStoredUserId(userRecord.id);
    return toSanitizedUser(userRecord);
  },

  async logout(): Promise<void> {
    await simulateLatency(100);
    writeStoredUserId(null);
  },

  async getCurrentUser(): Promise<AuthUser | null> {
    const userId = readStoredUserId();
    if (!userId) return null;
    const record = mockStore.users.find((u) => u.id === userId);
    if (!record || !record.is_active) {
      writeStoredUserId(null);
      return null;
    }
    return toSanitizedUser(record);
  },

  async restoreSession(): Promise<AuthUser | null> {
    return mockAuthService.getCurrentUser();
  },
};
