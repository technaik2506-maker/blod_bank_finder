import type { AuthUser, LoginPayload, UserRole } from '../../types/auth';
import {
  apiClient,
  hasCsrfCookie,
  performSingleFlightRefresh,
} from '../apiClient';
import { ApiClientError, extractApiError } from '../apiError';
import type { IAuthService } from '../contracts';
import { clearAccessToken, getAccessToken, setAccessToken } from '../tokenStore';

interface BackendAuthTokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: AuthUser;
}

export const apiAuthService: IAuthService = {
  async login(payload: LoginPayload, expectedRole?: UserRole): Promise<AuthUser> {
    try {
      const response = await apiClient.post<BackendAuthTokenResponse>(
        '/auth/login',
        {
          username: payload.username.trim(),
          password: payload.password,
        },
      );
      const { access_token, user } = response.data;
      setAccessToken(access_token);

      if (expectedRole && user.role !== expectedRole) {
        await apiAuthService.logout();
        throw new ApiClientError(
          expectedRole === 'admin'
            ? 'This login portal is for administrators only. Staff members should use Staff Login.'
            : 'This login portal is for blood bank staff only. Administrators should use Admin Login.',
          403,
          'PORTAL_ROLE_MISMATCH',
        );
      }

      return user;
    } catch (error) {
      throw extractApiError(error, 'Sign-in failed. Please verify your credentials.');
    }
  },

  async logout(): Promise<void> {
    try {
      if (hasCsrfCookie()) {
        await apiClient.post('/auth/logout');
      }
    } catch {
      // Always clear local in-memory access token even if server session already ended
    } finally {
      clearAccessToken();
    }
  },

  async getCurrentUser(): Promise<AuthUser | null> {
    try {
      const response = await apiClient.get<AuthUser>('/auth/me');
      return response.data;
    } catch (error) {
      const apiErr = extractApiError(error);
      if (apiErr.status === 401 || apiErr.status === 403) {
        clearAccessToken();
        return null;
      }
      throw apiErr;
    }
  },

  async restoreSession(): Promise<AuthUser | null> {
    if (!getAccessToken() && !hasCsrfCookie()) {
      return null;
    }

    try {
      if (!getAccessToken()) {
        await performSingleFlightRefresh();
      }
      const response = await apiClient.get<AuthUser>('/auth/me');
      return response.data;
    } catch {
      clearAccessToken();
      return null;
    }
  },
};
