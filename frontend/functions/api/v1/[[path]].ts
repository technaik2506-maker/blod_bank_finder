interface ProxyEnv {
  BACKEND_ORIGIN?: string;
}

interface PagesFunctionContext {
  request: Request;
  env: ProxyEnv;
}

const HOP_BY_HOP_REQUEST_HEADERS = new Set([
  'host',
  'connection',
  'keep-alive',
  'proxy-authenticate',
  'proxy-authorization',
  'te',
  'trailers',
  'transfer-encoding',
  'upgrade',
  'content-length',
]);

const HOP_BY_HOP_RESPONSE_HEADERS = new Set([
  'connection',
  'keep-alive',
  'proxy-authenticate',
  'proxy-authorization',
  'te',
  'trailers',
  'transfer-encoding',
  'upgrade',
  'content-encoding',
  'content-length',
  'set-cookie',
]);

function jsonError(status: number, code: string, message: string): Response {
  return new Response(
    JSON.stringify({
      error: {
        code,
        message,
        details: [],
      },
    }),
    {
      status,
      headers: {
        'Content-Type': 'application/json; charset=utf-8',
        'Cache-Control': 'no-store',
      },
    },
  );
}

/**
 * Same-origin API proxy (/api/v1/*) forwarding Cloudflare Pages traffic to Render.
 * Preserves HttpOnly refresh cookies, double-submit CSRF headers, and multiple Set-Cookie headers
 * on the Pages origin so SameSite=Lax cookies work without third-party cookie reliance.
 */
export async function onRequest(context: PagesFunctionContext): Promise<Response> {
  const rawOrigin = context.env.BACKEND_ORIGIN?.trim();
  if (!rawOrigin || !/^https?:\/\/[^/\s]+/i.test(rawOrigin)) {
    return jsonError(
      500,
      'PROXY_MISCONFIGURED',
      'Backend API origin is not configured for this environment.',
    );
  }

  const backendBase = rawOrigin.replace(/\/+$/, '');
  const incomingUrl = new URL(context.request.url);
  const targetUrl = `${backendBase}${incomingUrl.pathname}${incomingUrl.search}`;

  const forwardHeaders = new Headers();
  context.request.headers.forEach((value, key) => {
    const lower = key.toLowerCase();
    if (!HOP_BY_HOP_REQUEST_HEADERS.has(lower)) {
      forwardHeaders.set(key, value);
    }
  });

  const connectingIp = context.request.headers.get('CF-Connecting-IP');
  if (connectingIp) {
    forwardHeaders.set('X-Forwarded-For', connectingIp);
  }
  forwardHeaders.set('X-Forwarded-Proto', incomingUrl.protocol.replace(':', ''));
  forwardHeaders.set('X-Forwarded-Host', incomingUrl.host);

  const method = context.request.method.toUpperCase();
  const hasBody = method !== 'GET' && method !== 'HEAD';

  let upstreamResponse: Response;
  try {
    upstreamResponse = await fetch(targetUrl, {
      method,
      headers: forwardHeaders,
      body: hasBody ? context.request.body : undefined,
      redirect: 'manual',
    });
  } catch {
    return jsonError(
      502,
      'UPSTREAM_UNAVAILABLE',
      'Unable to reach backend API service. If using free hosting, the backend may be waking up—please retry shortly.',
    );
  }

  const responseHeaders = new Headers();
  upstreamResponse.headers.forEach((value, key) => {
    const lower = key.toLowerCase();
    if (!HOP_BY_HOP_RESPONSE_HEADERS.has(lower)) {
      responseHeaders.append(key, value);
    }
  });

  const rawHeaders = upstreamResponse.headers as Headers & {
    getSetCookie?: () => string[];
  };
  const setCookies =
    typeof rawHeaders.getSetCookie === 'function'
      ? rawHeaders.getSetCookie()
      : upstreamResponse.headers.get('set-cookie')
        ? [upstreamResponse.headers.get('set-cookie') as string]
        : [];

  for (const cookie of setCookies) {
    // Strip any upstream Domain attribute so cookies bind strictly to the Pages origin
    const sanitized = cookie.replace(/;\s*domain=[^;]+/gi, '');
    responseHeaders.append('Set-Cookie', sanitized);
  }

  return new Response(upstreamResponse.body, {
    status: upstreamResponse.status,
    statusText: upstreamResponse.statusText,
    headers: responseHeaders,
  });
}
