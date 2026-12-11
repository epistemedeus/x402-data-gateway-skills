import http from 'node:http';
import https from 'node:https';
import { lookup } from 'node:dns/promises';
import { isIP } from 'node:net';

export const USER_AGENT = 'McpToolBudget/0.1 (+https://neomorphic.io)';

const httpAgent = new http.Agent({ keepAlive: false });
const httpsAgent = new https.Agent({ keepAlive: false });

export function classifyUrl(raw, { allowLoopback = false } = {}) {
  let url;
  try {
    url = new URL(String(raw ?? '').trim());
  } catch {
    return { ok: false, reason: 'invalid_url' };
  }
  url.hash = '';
  if (url.username || url.password) return { ok: false, reason: 'credentials_in_url' };
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return { ok: false, reason: 'https_required' };
  const host = url.hostname.replace(/^\[|\]$/g, '').toLowerCase();
  if (host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '0:0:0:0:0:0:0:1') {
    if (!allowLoopback) return { ok: false, reason: 'loopback_blocked' };
  } else if (isPrivateHost(host)) {
    return { ok: false, reason: 'private_host' };
  }
  if (url.protocol !== 'https:' && !(allowLoopback && isLoopbackHost(host))) {
    return { ok: false, reason: 'https_required' };
  }
  return { ok: true, url };
}

export function isPrivateHost(host) {
  const name = String(host || '').replace(/^\[|\]$/g, '').toLowerCase().split('%')[0];
  if (!name) return true;
  if (name.endsWith('.local') || name.endsWith('.internal') || name === 'metadata.google.internal') return true;
  if (/^(?:\d+|0x[0-9a-f]+)$/i.test(name)) return true;
  if (name.includes(':')) return isPrivateAddress(name);
  return isPrivateV4(name);
}

function isLoopbackHost(host) {
  const name = String(host || '').replace(/^\[|\]$/g, '').toLowerCase();
  return name === 'localhost' || name === '::1' || name === '0:0:0:0:0:0:0:1' || isLoopbackV4(name);
}

function isLoopbackV4(host) {
  const match = host.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (!match) return false;
  const parts = match.slice(1).map(Number);
  return parts.every((part) => part <= 255) && parts[0] === 127;
}

function isPrivateV4(host) {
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
  if (a >= 224) return true;
  return false;
}

export function isPrivateAddress(address) {
  const ip = String(address || '').replace(/^\[|\]$/g, '').toLowerCase().split('%')[0];
  if (!ip) return true;
  if (ip.includes(':')) return isPrivateV6(ip);
  return isPrivateV4(ip);
}

function isPrivateV6(ip) {
  if (ip === '::' || ip === '::1') return true;
  const dotted = ip.match(/^::ffff:(\d{1,3}(?:\.\d{1,3}){3})$/);
  if (dotted) return isPrivateV4(dotted[1]);
  const mapped = ip.match(/^::ffff:([0-9a-f]{1,4}):([0-9a-f]{1,4})$/);
  if (mapped) {
    const hi = parseInt(mapped[1], 16);
    const lo = parseInt(mapped[2], 16);
    if (!Number.isFinite(hi) || !Number.isFinite(lo)) return true;
    return isPrivateV4(`${hi >> 8}.${hi & 255}.${lo >> 8}.${lo & 255}`);
  }
  const firstHex = ip.split(':')[0];
  if (!firstHex) return true;
  const first = parseInt(firstHex, 16);
  if (!Number.isFinite(first)) return true;
  if (first >= 0xfc00 && first <= 0xfdff) return true;
  if (first >= 0xfe80 && first <= 0xfebf) return true;
  return false;
}

function addressBlocked(address, allowLoopback) {
  if (!isPrivateAddress(address)) return false;
  if (allowLoopback && isLoopbackAddress(address)) return false;
  return true;
}

function isLoopbackAddress(address) {
  const ip = String(address || '').toLowerCase();
  if (ip === '::1') return true;
  const dotted = ip.match(/^::ffff:(\d{1,3}(?:\.\d{1,3}){3})$/);
  if (dotted) return isLoopbackV4(dotted[1]);
  return isLoopbackV4(ip);
}

export async function resolvePublic(hostname, { lookupImpl, allowLoopback = false } = {}) {
  const host = String(hostname || '').replace(/^\[|\]$/g, '').toLowerCase();
  let records;
  try {
    if (isIP(host)) {
      records = [{ address: host, family: isIP(host) === 6 ? 6 : 4 }];
    } else if (lookupImpl) {
      records = await lookupImpl(host);
    } else {
      records = await lookup(host, { all: true, verbatim: true });
    }
  } catch {
    return { ok: false, reason: 'dns_unresolved' };
  }
  if (!Array.isArray(records) || records.length === 0) return { ok: false, reason: 'dns_unresolved' };
  for (const record of records) {
    if (!record?.address || addressBlocked(record.address, allowLoopback)) {
      return { ok: false, reason: 'private_host' };
    }
  }
  const first = records[0];
  const family = first.family === 6 || isIP(first.address) === 6 ? 6 : 4;
  return { ok: true, address: first.address, family };
}

export function headerGet(headers, name) {
  if (!headers) return null;
  if (typeof headers.get === 'function') {
    const value = headers.get(name);
    return value == null || value === '' ? null : String(value);
  }
  const value = headers[String(name).toLowerCase()];
  if (Array.isArray(value)) {
    if (value.length === 0 || value[0] == null || value[0] === '') return null;
    return String(value[0]);
  }
  if (value == null || value === '') return null;
  return String(value);
}

function transportError(error) {
  const code = String(error?.code || '');
  const name = String(error?.name || '');
  const cause = String(error?.cause?.name || error?.cause?.code || '');
  const message = String(error?.message || '');
  if (
    name === 'TimeoutError'
    || name === 'AbortError'
    || cause === 'TimeoutError'
    || code === 'ABORT_ERR'
    || code === 'timeout'
    || /timeout/i.test(message)
  ) return 'timeout';
  if (/CERT_|ERR_TLS|UNABLE_TO_|SELF_SIGNED|EPROTO/i.test(`${code} ${message}`)) return 'tls_failed';
  return 'network';
}

function contentLength(headers) {
  const raw = headerGet(headers, 'content-length');
  if (raw == null) return null;
  const text = String(raw).split(',')[0].trim();
  if (!/^\d+$/.test(text)) return null;
  const value = Number(text);
  return Number.isSafeInteger(value) ? value : null;
}

function failed(reason, finalUrl, status = null, headers = {}) {
  return { error: reason, status, text: '', headers, finalUrl };
}

function isRedirect(status) {
  return status === 301 || status === 302 || status === 303 || status === 307 || status === 308;
}

async function readFetchBody(response, maxBytes) {
  if (!response.body || typeof response.body.getReader !== 'function') {
    const buf = Buffer.from(await response.arrayBuffer());
    if (buf.length > maxBytes) return { error: 'response_too_large' };
    return decodeUtf8(buf);
  }
  const reader = response.body.getReader();
  const chunks = [];
  let received = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    received += value.byteLength;
    if (received > maxBytes) {
      await reader.cancel().catch(() => {});
      return { error: 'response_too_large' };
    }
    chunks.push(Buffer.from(value));
  }
  return decodeUtf8(Buffer.concat(chunks));
}

function decodeUtf8(buf) {
  try {
    return { text: new TextDecoder('utf-8', { fatal: true }).decode(buf) };
  } catch {
    return { error: 'invalid_utf8' };
  }
}

async function fetchOnce(fetchImpl, url, options) {
  const headers = { ...options.headers };
  delete headers.host;
  let response;
  try {
    response = await fetchImpl(url.href, {
      method: options.method || 'POST',
      redirect: 'manual',
      signal: AbortSignal.timeout(options.timeoutMs),
      headers,
      body: options.body ?? '',
    });
  } catch (error) {
    return failed(transportError(error), url.href);
  }
  const declared = contentLength(response.headers);
  if (declared != null && declared > options.maxBytes) {
    await response.body?.cancel?.().catch(() => {});
    return failed('response_too_large', url.href, response.status, response.headers);
  }
  const read = await readFetchBody(response, options.maxBytes);
  if (read.error) return failed(read.error, url.href, response.status, response.headers);
  return { error: null, status: response.status, text: read.text, headers: response.headers, finalUrl: url.href };
}

function pinOnce(url, address, options) {
  const isHttps = url.protocol === 'https:';
  const lib = isHttps ? https : http;
  const port = url.port ? Number(url.port) : (isHttps ? 443 : 80);
  const body = options.body ?? '';
  const headers = { ...options.headers, host: url.host };
  headers['content-length'] = String(Buffer.byteLength(body));
  const requestOptions = {
    hostname: address.address,
    family: address.family === 6 ? 6 : 4,
    port,
    method: options.method || 'POST',
    path: `${url.pathname}${url.search}`,
    headers,
    agent: isHttps ? httpsAgent : httpAgent,
  };
  if (isHttps && isIP(url.hostname) === 0) requestOptions.servername = url.hostname;

  return new Promise((resolve) => {
    let settled = false;
    let timedOut = false;
    let reason = null;
    let timer = null;
    const finish = (value) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve(value);
    };
    const req = lib.request(requestOptions, (res) => {
      const chunks = [];
      let received = 0;
      res.on('data', (chunk) => {
        if (settled) return;
        received += chunk.length;
        if (received > options.maxBytes) {
          reason = 'response_too_large';
          res.destroy();
          req.destroy();
          finish(failed('response_too_large', url.href, res.statusCode, res.headers));
          return;
        }
        chunks.push(chunk);
      });
      res.on('end', () => {
        if (settled) return;
        const decoded = decodeUtf8(Buffer.concat(chunks));
        if (decoded.error) {
          finish(failed(decoded.error, url.href, res.statusCode, res.headers));
          return;
        }
        finish({ error: null, status: res.statusCode, text: decoded.text, headers: res.headers, finalUrl: url.href });
      });
      res.on('error', () => {
        finish(failed(reason || (timedOut ? 'timeout' : 'network'), url.href, res.statusCode || null, res.headers || {}));
      });
    });
    timer = setTimeout(() => {
      timedOut = true;
      reason = 'timeout';
      req.destroy();
      finish(failed('timeout', url.href));
    }, options.timeoutMs);
    req.on('error', (error) => {
      finish(failed(reason || (timedOut ? 'timeout' : transportError(error)), url.href));
    });
    req.end(body);
  });
}

export async function postJson(startUrl, options = {}) {
  const allowLoopback = options.allowLoopback === true;
  const redirects = Number.isInteger(options.redirects) ? options.redirects : 5;
  const timeoutMs = options.timeoutMs ?? 12_000;
  const maxBytes = options.maxBytes ?? 2_000_000;
  let current = startUrl;
  for (let hop = 0; hop <= redirects; hop += 1) {
    const classified = classifyUrl(current, { allowLoopback });
    if (!classified.ok) return failed(classified.reason, current);
    let address = null;
    if (!options.fetchImpl || options.lookupImpl) {
      const resolved = await resolvePublic(classified.url.hostname, {
        lookupImpl: options.lookupImpl,
        allowLoopback,
      });
      if (!resolved.ok) return failed(resolved.reason, classified.url.href);
      address = resolved;
    }
    const request = {
      method: options.method || 'POST',
      headers: options.headers,
      body: options.body ?? '',
      timeoutMs,
      maxBytes,
    };
    const response = options.fetchImpl
      ? await fetchOnce(options.fetchImpl, classified.url, request)
      : await pinOnce(classified.url, address, request);
    if (isRedirect(response.status)) {
      const location = headerGet(response.headers, 'location');
      if (!location || hop === redirects) return failed('too_many_redirects', classified.url.href, response.status, response.headers);
      current = new URL(location, classified.url).href;
      continue;
    }
    return { ...response, finalUrl: classified.url.href };
  }
  return failed('too_many_redirects', current);
}
