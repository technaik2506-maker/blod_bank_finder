import { useCallback, useState } from 'react';
import { searchService } from '../services';
import type {
  SearchBloodBanksParams,
  SearchBloodBanksResponse,
} from '../types/bloodBank';

export function useBloodSearch() {
  const [data, setData] = useState<SearchBloodBanksResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedBankId, setSelectedBankId] = useState<number | null>(null);

  const executeSearch = useCallback(async (params: SearchBloodBanksParams) => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await searchService.searchBloodBanks(params);
      setData(response);
      setSelectedBankId(response.results[0]?.id ?? null);
      return response;
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : 'An unexpected error occurred while searching.';
      setError(message);
      setData(null);
      setSelectedBankId(null);
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  return {
    data,
    isLoading,
    error,
    selectedBankId,
    setSelectedBankId,
    executeSearch,
  };
}
