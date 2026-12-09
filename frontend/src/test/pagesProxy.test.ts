import { afterEach, describe, expect, it, vi } from 'vitest';
import { onRequest } from '../../functions/api/v1/[[path]]';

describe('Cloudflare Pages same-origin API proxy function', () => {
  const originalFetch = globalThis.fetch;

  afterEach(() => {
    globalThis.fetch = originalFetch;
    vi.restoreAllMocks();
  });

  it('returns 500 PROXY_MISCONFIGURED when BACKEND_ORIGIN is missing or invalid', async () => {
    const req = new Request('https://example.pages.dev/api/v1/health');
    const res = await onRequest({ request: req, env: {} });
    expect(res.status).toBe(500);
    const body = await res.json();
    expect(body.error.code).toBe('PROXY_MISCONFIGURED');
  });

  it('forwards auth/CSRF headers, preserves query string, and relays multiple Set-Cookie headers cleanly', async () => {
    let forwardedUrl = '';
    let forwardedHostHeader: string | null = 'not-checked';
    let forwardedCsrfHeader: string | null = null;

    globalThis.fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      forwardedUrl = String(input);
      const headers = new Headers(init?.headers);
      forwardedHostHeader = headers.get('host');
      forwardedCsrfHeader = headers.get('x-csrf-token');

      const respHeaders = new Headers({ 'Content-Type': 'application/json' });
      respHeaders.append(
        'Set-Cookie',
        'refresh_token=abc123; Path=/api/v1/auth; HttpOnly; Secure; SameSite=Lax; Domain=api.onrender.com',
      );
      respHeaders.append(
        'Set-Cookie',
        'csrf_token=xyz789; Path=/; Secure; SameSite=Lax',
      );
      return new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: respHeaders,
      });
    }) as typeof fetch;

    const req = new Request('https://blood-bank.pages.dev/api/v1/auth/refresh?foo=bar', {
      method: 'POST',
      headers: {
        Host: 'blood-bank.pages.dev',
        'X-CSRF-Token': 'xyz789',
        'CF-Connecting-IP': '203.0.113.10',
      },
    });

    const res = await onRequest({
      request: req,
      env: { BACKEND_ORIGIN: 'https://blood-bank-finder-api.onrender.com/' },
    });

    expect(res.status).toBe(200);
    expect(forwardedUrl).toBe('https://blood-bank-finder-api.onrender.com/api/v1/auth/refresh?foo=bar');
    expect(forwardedHostHeader).toBeNull();
    expect(forwardedCsrfHeader).toBe('xyz789');

    const headersWithCookies = res.headers as Headers & { getSetCookie?: () => string[] };
    if (typeof headersWithCookies.getSetCookie === 'function') {
      const cookies = headersWithCookies.getSetCookie();
      expect(cookies.length).toBe(2);
      expect(cookies[0]).not.toMatch(/Domain=/i);
    }
  });

  it('returns 502 UPSTREAM_UNAVAILABLE if Render backend fetch fails', async () => {
    globalThis.fetch = vi.fn(async () => {
      throw new Error('ECONNREFUSED');
    }) as typeof fetch;

    const req = new Request('https://blood-bank.pages.dev/api/v1/health');
    const res = await onRequest({
      request: req,
      env: { BACKEND_ORIGIN: 'https://blood-bank-finder-api.onrender.com' },
    });
    expect(res.status).toBe(502);
    const body = await res.json();
    expect(body.error.code).toBe('UPSTREAM_UNAVAILABLE');
  });
});
