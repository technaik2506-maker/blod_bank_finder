import type {
  CreateStaffPayload,
  StaffAccount,
  UpdateStaffPayload,
} from '../../types/auth';
import type {
  BloodBank,
  CreateBloodBankPayload,
  UpdateBloodBankPayload,
} from '../../types/bloodBank';
import { apiClient } from '../apiClient';
import { extractApiError } from '../apiError';
import type { IAdminService } from '../contracts';

export const apiAdminService: IAdminService = {
  async listBloodBanks(filters?: {
    search?: string;
    isActive?: boolean | 'all';
  }): Promise<BloodBank[]> {
    try {
      const params: Record<string, string | boolean> = {};
      if (filters?.search?.trim()) {
        params.search = filters.search.trim();
      }
      if (filters?.isActive !== undefined && filters.isActive !== 'all') {
        params.is_active = filters.isActive;
      }
      const response = await apiClient.get<BloodBank[]>('/admin/blood-banks', {
        params,
      });
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to load blood banks.');
    }
  },

  async getBloodBank(id: number): Promise<BloodBank> {
    try {
      const response = await apiClient.get<BloodBank>(`/admin/blood-banks/${id}`);
      return response.data;
    } catch (error) {
      throw extractApiError(error, `Failed to load blood bank #${id}.`);
    }
  },

  async createBloodBank(payload: CreateBloodBankPayload): Promise<BloodBank> {
    try {
      const response = await apiClient.post<BloodBank>(
        '/admin/blood-banks',
        payload,
      );
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to register blood bank.');
    }
  },

  async updateBloodBank(
    id: number,
    payload: UpdateBloodBankPayload,
  ): Promise<BloodBank> {
    try {
      const response = await apiClient.put<BloodBank>(
        `/admin/blood-banks/${id}`,
        payload,
      );
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to update blood bank details.');
    }
  },

  async deactivateBloodBank(id: number): Promise<BloodBank> {
    try {
      await apiClient.patch(`/admin/blood-banks/${id}/deactivate`);
      return await apiAdminService.getBloodBank(id);
    } catch (error) {
      throw extractApiError(error, 'Failed to deactivate blood bank.');
    }
  },

  async listStaff(): Promise<StaffAccount[]> {
    try {
      const response = await apiClient.get<StaffAccount[]>('/admin/staff');
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to load staff accounts.');
    }
  },

  async createStaff(payload: CreateStaffPayload): Promise<StaffAccount> {
    try {
      const response = await apiClient.post<StaffAccount>(
        '/admin/staff',
        payload,
      );
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to create staff account.');
    }
  },

  async updateStaff(
    id: number,
    payload: UpdateStaffPayload,
  ): Promise<StaffAccount> {
    try {
      const response = await apiClient.patch<StaffAccount>(
        `/admin/staff/${id}`,
        payload,
      );
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to update staff account.');
    }
  },
};
