import { AxiosHeaders, type AxiosAdapter, type InternalAxiosRequestConfig } from 'axios';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { apiAdminService } from '../services/api/adminService';
import { apiAuthService } from '../services/api/authService';
import { apiSearchService } from '../services/api/searchService';
import { apiStaffService } from '../services/api/staffService';
import {
  apiClient,
  CSRF_COOKIE_NAME,
  CSRF_HEADER_NAME,
  readCookie,
} from '../services/apiClient';
import { ApiClientError, extractApiError } from '../services/apiError';
import {
  clearAccessToken,
  getAccessToken,
  registerSessionExpiredListener,
  setAccessToken,
} from '../services/tokenStore';
import { BLOOD_GROUPS } from '../types/bloodBank';

function makeJsonResponse<T>(
  config: InternalAxiosRequestConfig,
  status: number,
  data: T,
) {
  return {
    data,
    status,
    statusText: status === 200 ? 'OK' : 'Error',
    headers: new AxiosHeaders(),
    config,
  };
}

function makeAxiosError(
  config: InternalAxiosRequestConfig,
  status: number,
  data: unknown,
) {
  return Object.assign(new Error(`HTTP ${status}`), {
    isAxiosError: true,
    config,
    response: {
      status,
      statusText: 'Error',
      headers: new AxiosHeaders(),
      config,
      data,
    },
  });
}

describe('Phase 06 Frontend API Integration', () => {
  const originalAdapter = apiClient.defaults.adapter;

  beforeEach(() => {
    clearAccessToken();
    if (typeof window !== 'undefined' && typeof window.localStorage?.clear === 'function') {
      window.localStorage.clear();
    }
    if (typeof window !== 'undefined' && typeof window.sessionStorage?.clear === 'function') {
      window.sessionStorage.clear();
    }
    document.cookie = `${CSRF_COOKIE_NAME}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/`;
  });

  afterEach(() => {
    apiClient.defaults.adapter = originalAdapter;
    vi.restoreAllMocks();
  });

  it('keeps access tokens in memory only and never writes to browser storage', async () => {
    document.cookie = `${CSRF_COOKIE_NAME}=csrf-test-token; path=/`;

    const mockAdapter: AxiosAdapter = async (config) => {
      if (config.url === '/auth/login') {
        return makeJsonResponse(config, 200, {
          access_token: 'jwt-access-123',
          token_type: 'bearer',
          expires_in: 900,
          user: {
            id: 10,
            username: 'staff_user',
            role: 'staff',
            blood_bank_id: 2,
            is_active: true,
          },
        });
      }
      if (config.url === '/auth/logout') {
        return makeJsonResponse(config, 200, { message: 'Logged out.' });
      }
      return makeJsonResponse(config, 404, {});
    };
    apiClient.defaults.adapter = mockAdapter;

    const user = await apiAuthService.login(
      { username: 'staff_user', password: 'SecretPassword@1' },
      'staff',
    );
    expect(user.username).toBe('staff_user');
    expect(getAccessToken()).toBe('jwt-access-123');
    if (typeof window.localStorage?.length === 'number') {
      expect(window.localStorage.length).toBe(0);
    }
    if (typeof window.sessionStorage?.length === 'number') {
      expect(window.sessionStorage.length).toBe(0);
    }

    await apiAuthService.logout();
    expect(getAccessToken()).toBeNull();
  });

  it('reads cookie values accurately even when values contain "="', () => {
    document.cookie = `${CSRF_COOKIE_NAME}=abc%3Ddef==; path=/`;
    expect(readCookie(CSRF_COOKIE_NAME)).toBe('abc=def==');
  });

  it('attaches Bearer token and X-CSRF-Token and uses single-flight refresh on simultaneous 401s', async () => {
    setAccessToken('expired-token');
    document.cookie = `${CSRF_COOKIE_NAME}=csrf-xyz-789; path=/`;

    let refreshCount = 0;
    const seenHeaders: Array<{ url: string; auth?: string; csrf?: string }> = [];

    const mockAdapter: AxiosAdapter = async (config) => {
      const url = config.url || '';
      const auth = config.headers.get('Authorization')?.toString();
      const csrf = config.headers.get(CSRF_HEADER_NAME)?.toString();
      seenHeaders.push({ url, auth, csrf });

      if (url === '/auth/refresh') {
        refreshCount += 1;
        // Simulate brief async delay so concurrent requests coalesce onto one refresh
        await new Promise((r) => setTimeout(r, 15));
        return makeJsonResponse(config, 200, {
          access_token: 'fresh-access-456',
          token_type: 'bearer',
          expires_in: 900,
          user: {
            id: 10,
            username: 'staff_user',
            role: 'staff',
            blood_bank_id: 2,
            is_active: true,
          },
        });
      }

      if (url === '/staff/blood-stock' || url === '/staff/stock-history') {
        if (auth === 'Bearer expired-token') {
          throw makeAxiosError(config, 401, {
            error: { code: 'TOKEN_EXPIRED', message: 'Token expired' },
          });
        }
        if (url === '/staff/blood-stock') {
          return makeJsonResponse(config, 200, {
            blood_bank: {
              id: 2,
              name: 'Riverview Blood Bank',
              address: '10 River Rd',
              phone: '+91-20-5550101',
              latitude: 18.52,
              longitude: 73.85,
              is_active: true,
              stock_last_updated_at: '2026-12-10T00:00:00Z',
              created_at: '2026-12-01T00:00:00Z',
              updated_at: '2026-12-10T00:00:00Z',
            },
            stocks: BLOOD_GROUPS.map((g, idx) => ({
              id: idx + 1,
              blood_bank_id: 2,
              blood_group: g,
              units_available: 5,
              updated_at: '2026-12-10T00:00:00Z',
            })),
          });
        }
        return makeJsonResponse(config, 200, []);
      }

      throw makeAxiosError(config, 404, {});
    };

    apiClient.defaults.adapter = mockAdapter;

    const [stock, history] = await Promise.all([
      apiStaffService.getAssignedBankStock(),
      apiStaffService.getStockHistory(),
    ]);

    expect(refreshCount).toBe(1);
    expect(stock.blood_bank.id).toBe(2);
    expect(history).toEqual([]);
    expect(getAccessToken()).toBe('fresh-access-456');

    const refreshCall = seenHeaders.find((h) => h.url === '/auth/refresh');
    expect(refreshCall?.csrf).toBe('csrf-xyz-789');
  });

  it('notifies session expiration listener when refresh fails and skips retry loops', async () => {
    setAccessToken('expired-token');
    document.cookie = `${CSRF_COOKIE_NAME}=csrf-xyz-789; path=/`;

    const expiredListener = vi.fn();
    const unsubscribe = registerSessionExpiredListener(expiredListener);

    let stockAttempts = 0;
    const mockAdapter: AxiosAdapter = async (config) => {
      if (config.url === '/auth/refresh') {
        throw makeAxiosError(config, 401, {
          error: { code: 'REFRESH_REVOKED', message: 'Refresh revoked' },
        });
      }
      if (config.url === '/staff/blood-stock') {
        stockAttempts += 1;
        throw makeAxiosError(config, 401, {
          error: { code: 'TOKEN_EXPIRED', message: 'Expired' },
        });
      }
      throw makeAxiosError(config, 404, {});
    };
    apiClient.defaults.adapter = mockAdapter;

    await expect(apiStaffService.getAssignedBankStock()).rejects.toThrow();
    expect(stockAttempts).toBe(1);
    expect(expiredListener).toHaveBeenCalledTimes(1);
    expect(getAccessToken()).toBeNull();
    unsubscribe();
  });

  it('skips refresh endpoint on restoreSession when no CSRF cookie is present', async () => {
    let called = false;
    apiClient.defaults.adapter = async (config) => {
      called = true;
      return makeJsonResponse(config, 200, {});
    };

    const restored = await apiAuthService.restoreSession();
    expect(restored).toBeNull();
    expect(called).toBe(false);
  });

  it('maps backend SearchResponse DTO cleanly and never falls back to mock data on failure', async () => {
    let capturedParams: Record<string, unknown> | undefined;
    apiClient.defaults.adapter = async (config) => {
      capturedParams = config.params as Record<string, unknown>;
      return makeJsonResponse(config, 200, {
        search_origin: {
          source: 'gps',
          query: null,
          display_name: 'GPS (18.5204, 73.8567)',
          latitude: 18.5204,
          longitude: 73.8567,
        },
        selected_blood_group: 'O+',
        radius_km: 10,
        result_count: 1,
        disclaimer:
          'Blood availability is subject to change. Please contact the blood bank directly to confirm stock availability before travelling.',
        emergency_number: '112',
        results: [
          {
            bank_id: 5,
            bank_name: 'Metro Blood Bank',
            address: '12 Station Rd, Pune',
            phone: '+91-20-26001122',
            latitude: 18.525,
            longitude: 73.86,
            blood_group: 'O+',
            units_available: 8,
            distance_km: 0.72,
            stock_updated_at: '2026-12-08T00:00:00Z',
            is_outdated: true,
            directions_url: 'https://www.openstreetmap.org/directions?to=18.525,73.86',
          },
        ],
      });
    };

    const res = await apiSearchService.searchBloodBanks({
      blood_group: 'O+',
      radius_km: 10,
      lat: 18.5204,
      lng: 73.8567,
    });

    expect(capturedParams).toEqual({
      blood_group: 'O+',
      radius_km: 10,
      latitude: 18.5204,
      longitude: 73.8567,
    });
    expect(res.resolved_location.source).toBe('gps');
    expect(res.total_results).toBe(1);
    expect(res.results[0].id).toBe(5);
    expect(res.results[0].freshness_status).toBe('MAY_BE_OUTDATED');
    expect(res.results[0].outdated_warning).toBe('MAY BE OUTDATED');

    // Simulate backend down -> must reject, never return mock results
    apiClient.defaults.adapter = async (config) => {
      throw Object.assign(new Error('Network Error'), {
        isAxiosError: true,
        config,
      });
    };
    await expect(
      apiSearchService.searchBloodBanks({
        blood_group: 'O+',
        radius_km: 10,
        location: 'Pune',
      }),
    ).rejects.toThrow(/Unable to connect to the server/i);
  });

  it('sends staff updates without blood_bank_id and routes admin deactivation properly', async () => {
    document.cookie = `${CSRF_COOKIE_NAME}=csrf-admin; path=/`;
    const calls: Array<{ method?: string; url?: string; data?: unknown }> = [];

    apiClient.defaults.adapter = async (config) => {
      calls.push({
        method: config.method,
        url: config.url,
        data: config.data ? JSON.parse(String(config.data)) : undefined,
      });

      if (config.url === '/staff/blood-stock' && config.method === 'put') {
        return makeJsonResponse(config, 200, {
          blood_bank: { id: 3, name: 'Assigned Bank' },
          stocks: [],
        });
      }
      if (config.url === '/admin/blood-banks/7/deactivate') {
        return makeJsonResponse(config, 200, {
          message: 'Deactivated',
          blood_bank_id: 7,
          is_active: false,
        });
      }
      if (config.url === '/admin/blood-banks/7' && config.method === 'get') {
        return makeJsonResponse(config, 200, {
          id: 7,
          name: 'Deactivated Bank',
          address: 'Test',
          phone: '+91-20-1234567',
          latitude: 18.5,
          longitude: 73.8,
          is_active: false,
          stock_last_updated_at: null,
          created_at: '2026-12-01T00:00:00Z',
          updated_at: '2026-12-10T00:00:00Z',
        });
      }
      throw makeAxiosError(config, 404, {});
    };

    await apiStaffService.updateAssignedBankStock(
      BLOOD_GROUPS.map((g) => ({ blood_group: g, units_available: 3 })),
    );
    expect(calls[0].url).toBe('/staff/blood-stock');
    expect(calls[0].data).not.toHaveProperty('blood_bank_id');

    const deactivated = await apiAdminService.deactivateBloodBank(7);
    expect(deactivated.is_active).toBe(false);
    expect(calls[1].url).toBe('/admin/blood-banks/7/deactivate');
    expect(calls[2].url).toBe('/admin/blood-banks/7');
  });

  it('extracts clear user-facing errors across HTTP status codes and timeouts', () => {
    const dummyCfg = { headers: new AxiosHeaders() } as InternalAxiosRequestConfig;

    const err422 = extractApiError(
      makeAxiosError(dummyCfg, 422, {
        error: {
          code: 'VALIDATION_ERROR',
          details: [{ field: 'body.latitude', message: 'must be <= 90' }],
        },
      }),
    );
    expect(err422).toBeInstanceOf(ApiClientError);
    expect(err422.status).toBe(422);
    expect(err422.message).toContain('latitude: must be <= 90');

    const err403 = extractApiError(makeAxiosError(dummyCfg, 403, {}));
    expect(err403.status).toBe(403);
    expect(err403.message).toMatch(/permission/i);

    const err429 = extractApiError(makeAxiosError(dummyCfg, 429, {}));
    expect(err429.status).toBe(429);
    expect(err429.message).toMatch(/too many attempts/i);

    const errTimeout = extractApiError(
      Object.assign(new Error('timeout'), {
        isAxiosError: true,
        code: 'ECONNABORTED',
        config: dummyCfg,
      }),
    );
    expect(errTimeout.code).toBe('TIMEOUT');
  });
});
