const USER_AGENT = 'NeomorphicWebExtractor/0.1 (+https://neomorphic.io)';

export function classifyUrl(raw, { allowLoopback = false } = {}) {
  let url;
  try {
    url = new URL(String(raw).trim());
  } catch {
    return { ok: false, reason: 'invalid_url' };
  }
  if (url.username || url.password) return { ok: false, reason: 'credentials_in_url' };
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return { ok: false, reason: 'https_required' };
  const host = url.hostname.replace(/^\[|\]$/g, '').toLowerCase();
  const loopback = host === 'localhost' || host === '127.0.0.1' || host === '::1';
  if (loopback) {
    if (allowLoopback) return { ok: true, url };
    return { ok: false, reason: 'loopback_blocked' };
  }
  if (isPrivateHost(host)) return { ok: false, reason: 'private_host' };
  if (url.protocol !== 'https:') return { ok: false, reason: 'https_required' };
  return { ok: true, url };
}

function isPrivateHost(host) {
  if (host.endsWith('.local') || host.endsWith('.internal') || host === 'metadata.google.internal') return true;
  if (host.includes(':')) {
    const bare = host.toLowerCase();
    return bare === '::1' || bare.startsWith('fe80:') || bare.startsWith('fc') || bare.startsWith('fd');
  }
  const match = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (!match) return false;
  const parts = match.slice(1).map(Number);
  if (parts.some((part) => part > 255)) return true;
  const [a, b] = parts;
  if (a === 0 || a === 10 || a === 127) return true;
  if (a === 169 && b === 254) return true;
  if (a === 172 && b >= 16 && b <= 31) return true;
  if (a === 192 && b === 168) return true;
  if (a === 100 && b >= 64 && b <= 127) return true;
  return false;
}

async function readBody(response, maxBytes) {
  if (!response.body || typeof response.body.getReader !== 'function') {
    const text = await response.text();
    const buf = Buffer.from(text);
    if (buf.length <= maxBytes) return { text, truncated: false };
    return { text: buf.subarray(0, maxBytes).toString('utf8'), truncated: true };
  }
  const reader = response.body.getReader();
  const chunks = [];
  let size = 0;
  let truncated = false;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const buf = Buffer.from(value);
    if (size + buf.length > maxBytes) {
      chunks.push(buf.subarray(0, maxBytes - size));
      truncated = true;
      await reader.cancel();
      break;
    }
    chunks.push(buf);
    size += buf.length;
  }
  return { text: Buffer.concat(chunks).toString('utf8'), truncated };
}

export async function fetchPublic(rawUrl, options = {}) {
  const fetchImpl = options.fetchImpl || globalThis.fetch;
  const allowLoopback = options.allowLoopback === true;
  const timeoutMs = options.timeoutMs ?? 12_000;
  const maxBytes = options.maxBytes ?? 1_500_000;
  const redirectCap = options.redirects ?? 5;
  let current = rawUrl;
  for (let hop = 0; hop <= redirectCap; hop += 1) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetchImpl(current, {
        method: options.method || 'GET',
        redirect: 'manual',
        signal: controller.signal,
        headers: {
          'user-agent': USER_AGENT,
          accept: options.accept || 'text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8',
        },
      });
      if ([301, 302, 303, 307, 308].includes(response.status)) {
        await response.body?.cancel?.();
        const location = response.headers.get('location');
        if (!location || hop === redirectCap) {
          return { status: response.status, error: 'too_many_redirects', body: '', headers: response.headers, finalUrl: current, truncated: false };
        }
        const next = new URL(location, current).href;
        const classified = classifyUrl(next, { allowLoopback });
        if (!classified.ok) {
          return { status: response.status, error: classified.reason, body: '', headers: response.headers, finalUrl: current, truncated: false };
        }
        current = classified.url.href;
        continue;
      }
      if (options.readBody === false) {
        await response.body?.cancel?.();
        return { status: response.status, error: null, body: '', headers: response.headers, finalUrl: current, truncated: false };
      }
      const body = await readBody(response, maxBytes);
      return {
        status: response.status,
        error: null,
        body: body.text,
        headers: response.headers,
        finalUrl: current,
        truncated: body.truncated,
      };
    } catch (error) {
      const reason = error?.name === 'AbortError' ? 'timeout' : 'network';
      return { status: null, error: reason, body: '', headers: new Headers(), finalUrl: current, truncated: false };
    } finally {
      clearTimeout(timer);
    }
  }
  return { status: null, error: 'too_many_redirects', body: '', headers: new Headers(), finalUrl: current, truncated: false };
}
