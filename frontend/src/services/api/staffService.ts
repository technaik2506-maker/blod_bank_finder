import type {
  BankStockOverview,
  StockUpdateEntry,
  StockUpdateLogItem,
} from '../../types/bloodBank';
import { apiClient } from '../apiClient';
import { extractApiError } from '../apiError';
import type { IStaffService } from '../contracts';

export const apiStaffService: IStaffService = {
  async getAssignedBankStock(): Promise<BankStockOverview> {
    try {
      const response = await apiClient.get<BankStockOverview>('/staff/blood-stock');
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to load assigned blood bank inventory.');
    }
  },

  async updateAssignedBankStock(
    stocks: StockUpdateEntry[],
  ): Promise<BankStockOverview> {
    try {
      const response = await apiClient.put<BankStockOverview>(
        '/staff/blood-stock',
        { stocks },
      );
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to save blood stock updates.');
    }
  },

  async getStockHistory(limit = 20, offset = 0): Promise<StockUpdateLogItem[]> {
    try {
      const response = await apiClient.get<StockUpdateLogItem[]>(
        '/staff/stock-history',
        { params: { limit, offset } },
      );
      return response.data;
    } catch (error) {
      throw extractApiError(error, 'Failed to load stock update history.');
    }
  },
};
