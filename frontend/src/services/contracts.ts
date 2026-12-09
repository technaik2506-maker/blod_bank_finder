import type {
  AuthUser,
  CreateStaffPayload,
  LoginPayload,
  StaffAccount,
  UpdateStaffPayload,
  UserRole,
} from '../types/auth';
import type {
  BankStockOverview,
  BloodBank,
  CreateBloodBankPayload,
  SearchBloodBanksParams,
  SearchBloodBanksResponse,
  StockUpdateEntry,
  StockUpdateLogItem,
  UpdateBloodBankPayload,
} from '../types/bloodBank';

export interface ISearchService {
  searchBloodBanks(params: SearchBloodBanksParams): Promise<SearchBloodBanksResponse>;
}

export interface IAuthService {
  login(payload: LoginPayload, expectedRole?: UserRole): Promise<AuthUser>;
  logout(): Promise<void>;
  restoreSession(): Promise<AuthUser | null>;
  getCurrentUser(): Promise<AuthUser | null>;
}

export interface IStaffService {
  getAssignedBankStock(): Promise<BankStockOverview>;
  updateAssignedBankStock(
    stocks: StockUpdateEntry[],
  ): Promise<BankStockOverview>;
  getStockHistory(limit?: number, offset?: number): Promise<StockUpdateLogItem[]>;
}

export interface IAdminService {
  listBloodBanks(filters?: {
    search?: string;
    isActive?: boolean | 'all';
  }): Promise<BloodBank[]>;
  getBloodBank(id: number): Promise<BloodBank>;
  createBloodBank(payload: CreateBloodBankPayload): Promise<BloodBank>;
  updateBloodBank(id: number, payload: UpdateBloodBankPayload): Promise<BloodBank>;
  deactivateBloodBank(id: number): Promise<BloodBank>;
  listStaff(): Promise<StaffAccount[]>;
  createStaff(payload: CreateStaffPayload): Promise<StaffAccount>;
  updateStaff(id: number, payload: UpdateStaffPayload): Promise<StaffAccount>;
}
