/**
 * In-memory access token store.
 * Access tokens are NEVER written to localStorage or sessionStorage.
 * Refresh tokens reside in an HttpOnly cookie managed exclusively by the backend.
 */
let accessToken: string | null = null;
let sessionExpiredListener: (() => void) | null = null;

export function getAccessToken(): string | null {
  return accessToken;
}

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function clearAccessToken(): void {
  accessToken = null;
}

export function registerSessionExpiredListener(listener: () => void): () => void {
  sessionExpiredListener = listener;
  return () => {
    if (sessionExpiredListener === listener) {
      sessionExpiredListener = null;
    }
  };
}

export function notifySessionExpired(): void {
  clearAccessToken();
  if (sessionExpiredListener) {
    sessionExpiredListener();
  }
}
