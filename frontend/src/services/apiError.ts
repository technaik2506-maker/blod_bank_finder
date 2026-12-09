import axios from 'axios';

export class ApiClientError extends Error {
  status: number | null;
  code: string;

  constructor(message: string, status: number | null = null, code = 'API_ERROR') {
    super(message);
    this.name = 'ApiClientError';
    this.status = status;
    this.code = code;
  }
}

interface BackendErrorDetail {
  field?: string | null;
  message?: string;
}

interface BackendErrorPayload {
  error?: {
    code?: string;
    message?: string;
    details?: BackendErrorDetail[];
  };
  detail?: string;
}

export function extractApiError(error: unknown, fallbackMessage = 'Request failed. Please try again.'): ApiClientError {
  if (error instanceof ApiClientError) {
    return error;
  }

  if (axios.isAxiosError(error)) {
    if (error.code === 'ECONNABORTED') {
      return new ApiClientError(
        'The request timed out. Please check your connection and try again.',
        null,
        'TIMEOUT',
      );
    }

    if (!error.response) {
      return new ApiClientError(
        'Unable to connect to the server. Please verify the backend service is running.',
        null,
        'NETWORK_ERROR',
      );
    }

    const status = error.response.status;
    const payload = (error.response.data || {}) as BackendErrorPayload;
    const code = payload.error?.code || `HTTP_${status}`;
    const backendMessage = payload.error?.message || payload.detail;
    const details = payload.error?.details;

    if (status === 422) {
      const detailText =
        Array.isArray(details) && details.length > 0
          ? details
              .map((d) => (d.field ? `${d.field.replace(/^body\.|^query\./, '')}: ${d.message}` : d.message))
              .filter(Boolean)
              .join('; ')
          : null;
      return new ApiClientError(
        detailText || backendMessage || 'Some provided inputs are invalid. Please review the form.',
        status,
        code,
      );
    }

    if (status === 401) {
      return new ApiClientError(
        backendMessage || 'Your session has expired or you are not signed in.',
        status,
        code,
      );
    }

    if (status === 403) {
      return new ApiClientError(
        backendMessage || 'You do not have permission to perform this action.',
        status,
        code,
      );
    }

    if (status === 429) {
      return new ApiClientError(
        backendMessage || 'Too many attempts. Please wait a moment before trying again.',
        status,
        code,
      );
    }

    if (status >= 500) {
      return new ApiClientError(
        status === 503 && backendMessage
          ? backendMessage
          : 'A server error occurred while processing your request. Please try again shortly.',
        status,
        code,
      );
    }

    return new ApiClientError(backendMessage || fallbackMessage, status, code);
  }

  if (error instanceof Error) {
    return new ApiClientError(error.message, null, 'CLIENT_ERROR');
  }

  return new ApiClientError(fallbackMessage, null, 'UNKNOWN_ERROR');
}
