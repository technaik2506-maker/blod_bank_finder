import { MOCK_GEOCODED_LOCATIONS } from '../../mocks/bloodBanks';
import {
  NATIONAL_EMERGENCY_NUMBER,
  PUBLIC_DISCLAIMER,
  type SearchBloodBanksParams,
  type SearchBloodBanksResponse,
  type SearchResultBank,
} from '../../types/bloodBank';
import { isStockOutdated, sanitizeLocationQuery } from '../../utils/formatters';
import { buildDirectionsUrl, calculateHaversineKm } from '../../utils/geo';
import type { ISearchService } from '../contracts';
import { mockStore, simulateLatency } from './mockStore';

export class MockSearchError extends Error {
  code: string;
  constructor(code: string, message: string) {
    super(message);
    this.code = code;
    this.name = 'MockSearchError';
  }
}

export const mockSearchService: ISearchService = {
  async searchBloodBanks(
    params: SearchBloodBanksParams,
  ): Promise<SearchBloodBanksResponse> {
    await simulateLatency(260);

    let searchLat: number;
    let searchLng: number;
    let displayName: string;
    let source: 'gps' | 'geocoded';
    let queryLabel: string | undefined;

    if (typeof params.lat === 'number' && typeof params.lng === 'number') {
      if (
        Number.isNaN(params.lat) ||
        Number.isNaN(params.lng) ||
        params.lat < -90 ||
        params.lat > 90 ||
        params.lng < -180 ||
        params.lng > 180
      ) {
        throw new MockSearchError(
          'INVALID_COORDINATES',
          'Provided GPS coordinates are out of valid bounds.',
        );
      }
      searchLat = params.lat;
      searchLng = params.lng;
      source = 'gps';
      displayName = `Your GPS Location (${searchLat.toFixed(4)}, ${searchLng.toFixed(4)})`;
    } else if (params.location) {
      const cleaned = sanitizeLocationQuery(params.location).toLowerCase();
      if (cleaned.length < 2) {
        throw new MockSearchError(
          'VALIDATION_ERROR',
          'Please enter a valid city name or pincode (at least 2 characters).',
        );
      }
      if (cleaned === 'simulate-error') {
        throw new MockSearchError(
          'GEOCODING_UNAVAILABLE',
          'Location lookup service is temporarily unavailable. Please try again or use GPS.',
        );
      }

      const match = MOCK_GEOCODED_LOCATIONS.find((place) =>
        place.aliases.some(
          (alias) => alias === cleaned || cleaned.includes(alias),
        ),
      );

      if (!match) {
        throw new MockSearchError(
          'LOCATION_NOT_FOUND',
          `No demonstration coordinates matched "${params.location}". Try "Pune", "411001", "Mumbai", "400001", or "Use My Location".`,
        );
      }

      searchLat = match.latitude;
      searchLng = match.longitude;
      source = 'geocoded';
      queryLabel = params.location.trim();
      displayName = match.display_name;
    } else {
      throw new MockSearchError(
        'MISSING_LOCATION',
        'Please enter a city/pincode or use your current GPS location.',
      );
    }

    const nowMs = Date.now();
    const results: SearchResultBank[] = [];

    for (const bank of mockStore.bloodBanks) {
      if (!bank.is_active) {
        continue;
      }

      const stocks = mockStore.bloodStocks[bank.id] || [];
      const groupStock = stocks.find(
        (s) => s.blood_group === params.blood_group,
      );
      if (!groupStock || groupStock.units_available <= 0) {
        continue;
      }

      const distanceKm = calculateHaversineKm(
        searchLat,
        searchLng,
        bank.latitude,
        bank.longitude,
      );

      if (distanceKm > params.radius_km) {
        continue;
      }

      const outdated = isStockOutdated(bank.stock_last_updated_at, nowMs);

      results.push({
        id: bank.id,
        name: bank.name,
        address: bank.address,
        phone: bank.phone,
        latitude: bank.latitude,
        longitude: bank.longitude,
        distance_km: distanceKm,
        blood_group: params.blood_group,
        units_available: groupStock.units_available,
        stock_last_updated_at: bank.stock_last_updated_at,
        freshness_status: outdated ? 'MAY_BE_OUTDATED' : 'FRESH',
        is_outdated: outdated,
        outdated_warning: outdated ? 'MAY BE OUTDATED' : null,
        directions_url: buildDirectionsUrl(
          searchLat,
          searchLng,
          bank.latitude,
          bank.longitude,
        ),
      });
    }

    results.sort((a, b) => {
      if (a.distance_km !== b.distance_km) {
        return a.distance_km - b.distance_km;
      }
      return b.units_available - a.units_available;
    });

    return {
      blood_group: params.blood_group,
      radius_km: params.radius_km,
      resolved_location: {
        source,
        query: queryLabel,
        display_name: displayName,
        latitude: searchLat,
        longitude: searchLng,
      },
      disclaimer: PUBLIC_DISCLAIMER,
      emergency_number: NATIONAL_EMERGENCY_NUMBER,
      total_results: results.length,
      results,
    };
  },
};
