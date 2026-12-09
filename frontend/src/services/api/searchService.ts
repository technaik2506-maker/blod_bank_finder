import type {
  BloodGroup,
  SearchBloodBanksParams,
  SearchBloodBanksResponse,
  SearchRadius,
} from '../../types/bloodBank';
import { apiClient } from '../apiClient';
import { extractApiError } from '../apiError';
import type { ISearchService } from '../contracts';

interface BackendSearchOrigin {
  source: 'gps' | 'geocoded';
  query?: string | null;
  display_name: string;
  latitude: number;
  longitude: number;
}

interface BackendSearchResultItem {
  bank_id: number;
  bank_name: string;
  address: string;
  phone: string;
  latitude: number;
  longitude: number;
  blood_group: BloodGroup;
  units_available: number;
  distance_km: number;
  stock_updated_at: string | null;
  is_outdated: boolean;
  directions_url: string;
}

interface BackendSearchResponse {
  search_origin: BackendSearchOrigin;
  selected_blood_group: BloodGroup;
  radius_km: SearchRadius;
  result_count: number;
  disclaimer: string;
  emergency_number: string;
  results: BackendSearchResultItem[];
}

export const apiSearchService: ISearchService = {
  async searchBloodBanks(
    params: SearchBloodBanksParams,
  ): Promise<SearchBloodBanksResponse> {
    try {
      const queryParams: Record<string, string | number> = {
        blood_group: params.blood_group,
        radius_km: params.radius_km,
      };
      if (typeof params.lat === 'number' && typeof params.lng === 'number') {
        queryParams.latitude = params.lat;
        queryParams.longitude = params.lng;
      } else if (params.location) {
        queryParams.location = params.location;
      }

      const response = await apiClient.get<BackendSearchResponse>(
        '/blood-banks/search',
        { params: queryParams },
      );
      const data = response.data;

      return {
        blood_group: data.selected_blood_group,
        radius_km: data.radius_km,
        resolved_location: {
          source: data.search_origin.source,
          query: data.search_origin.query ?? undefined,
          display_name: data.search_origin.display_name,
          latitude: data.search_origin.latitude,
          longitude: data.search_origin.longitude,
        },
        disclaimer: data.disclaimer,
        emergency_number: data.emergency_number,
        total_results: data.result_count,
        results: data.results.map((item) => ({
          id: item.bank_id,
          name: item.bank_name,
          address: item.address,
          phone: item.phone,
          latitude: item.latitude,
          longitude: item.longitude,
          distance_km: item.distance_km,
          blood_group: item.blood_group,
          units_available: item.units_available,
          stock_last_updated_at: item.stock_updated_at,
          freshness_status: item.is_outdated ? 'MAY_BE_OUTDATED' : 'FRESH',
          is_outdated: item.is_outdated,
          outdated_warning: item.is_outdated ? 'MAY BE OUTDATED' : null,
          directions_url: item.directions_url,
        })),
      };
    } catch (error) {
      throw extractApiError(error, 'Unable to search blood banks right now.');
    }
  },
};
