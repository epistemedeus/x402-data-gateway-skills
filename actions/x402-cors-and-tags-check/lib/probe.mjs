import { QA_HEADER, QA_HEADER_VALUE, USER_AGENT } from './constants.mjs';

const REDIRECT = new Set([301, 302, 303, 307, 308]);

export function assertProbeUrl(value, allowLoopback) {
  let url;
  try {
    url = new URL(value);
  } catch {
    const error = new Error(`Not a URL: ${value}`);
    error.code = 'bad_url';
    throw error;
  }
  if (url.username || url.password) {
    const error = new Error(`Refusing credentials in URL: ${url.origin}`);
    error.code = 'bad_url';
    throw error;
  }
  const loopback = url.hostname === '127.0.0.1' || url.hostname === 'localhost' || url.hostname === '::1';
  if (url.protocol === 'http:' && allowLoopback && loopback) return url;
  if (url.protocol !== 'https:') {
    const error = new Error(`Only https URLs are probed (${url.protocol}//${url.host}).`);
    error.code = 'bad_url';
    throw error;
  }
  return url;
}

function headerOverflow(error) {
  const code = error?.cause?.code || error?.code || '';
  const message = `${error?.message || ''} ${error?.cause?.message || ''}`;
  return code === 'UND_ERR_HEADERS_OVERFLOW' || /headers overflow|max-http-header-size/i.test(message);
}

async function readLimited(response, maxBytes) {
  if (!response.body) return Buffer.alloc(0);
  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  while (total < maxBytes) {
    const step = await reader.read();
    if (step.done) break;
    const buf = Buffer.from(step.value);
    chunks.push(buf);
    total += buf.length;
  }
  await reader.cancel().catch(() => {});
  return Buffer.concat(chunks, Math.min(total, maxBytes));
}

export async function requestOnce(method, target, options) {
  const headers = {
    'user-agent': USER_AGENT,
    [QA_HEADER]: QA_HEADER_VALUE,
    origin: options.origin,
    accept: 'application/json, text/plain;q=0.9, */*;q=0.1',
  };
  if (method === 'OPTIONS') {
    headers['access-control-request-method'] = 'GET';
    headers['access-control-request-headers'] = 'PAYMENT-SIGNATURE, Content-Type';
  }
  let current = target;
  const chain = [];
  for (let hop = 0; hop <= 5; hop += 1) {
    const response = await fetch(current, {
      method,
      redirect: 'manual',
      headers,
      cache: 'no-store',
      signal: AbortSignal.timeout(options.timeoutMs),
    });
    if (REDIRECT.has(response.status)) {
      const location = response.headers.get('location');
      if (!location) {
        const error = new Error(`HTTP ${response.status} from ${current} had no Location.`);
        error.code = 'bad_redirect';
        throw error;
      }
      const next = new URL(location, current);
      assertProbeUrl(next.href, options.allowLoopback);
      chain.push({ status: response.status, from: current, to: next.href });
      current = next.href;
      await response.body?.cancel?.().catch(() => {});
      continue;
    }
    const paymentRequired = response.headers.get('payment-required');
    let bodyTags = null;
    if (method === 'GET' && response.status === 402 && (paymentRequired == null || paymentRequired === '')) {
      const body = await readLimited(response, 65536);
      const type = response.headers.get('content-type') || '';
      if (type.includes('json') || body[0] === 0x7b) {
        try {
          const parsed = JSON.parse(body.toString('utf8'));
          if (parsed && parsed.resource && Object.prototype.hasOwnProperty.call(parsed.resource, 'tags')) {
            bodyTags = parsed.resource.tags;
          }
        } catch {
          bodyTags = null;
        }
      }
    } else {
      await response.body?.cancel?.().catch(() => {});
    }
    return {
      status: response.status,
      finalUrl: current,
      chain,
      exposeHeaders: response.headers.get('access-control-expose-headers'),
      allowHeaders: response.headers.get('access-control-allow-headers'),
      allowOrigin: response.headers.get('access-control-allow-origin'),
      allowMethods: response.headers.get('access-control-allow-methods'),
      paymentRequired,
      bodyTags,
    };
  }
  const error = new Error(`More than 5 redirects from ${target}.`);
  error.code = 'bad_redirect';
  throw error;
}

export async function fetchText(target, options, maxBytes = 4_000_000) {
  assertProbeUrl(target, options.allowLoopback);
  let current = target;
  for (let hop = 0; hop <= 5; hop += 1) {
    const response = await fetch(current, {
      method: 'GET',
      redirect: 'manual',
      headers: {
        'user-agent': USER_AGENT,
        [QA_HEADER]: QA_HEADER_VALUE,
        accept: 'application/json, application/yaml, text/yaml, */*;q=0.1',
      },
      cache: 'no-store',
      signal: AbortSignal.timeout(options.timeoutMs),
    });
    if (REDIRECT.has(response.status)) {
      const location = response.headers.get('location');
      if (!location) {
        const error = new Error(`HTTP ${response.status} from ${current} had no Location.`);
        error.code = 'bad_redirect';
        throw error;
      }
      const next = new URL(location, current);
      assertProbeUrl(next.href, options.allowLoopback);
      current = next.href;
      await response.body?.cancel?.().catch(() => {});
      continue;
    }
    const body = await readLimited(response, maxBytes + 1);
    if (body.length > maxBytes) {
      const error = new Error(`Response from ${current} exceeds ${maxBytes} bytes.`);
      error.code = 'body_too_large';
      throw error;
    }
    return {
      status: response.status,
      finalUrl: current,
      text: body.toString('utf8'),
    };
  }
  const error = new Error(`More than 5 redirects from ${target}.`);
  error.code = 'bad_redirect';
  throw error;
}

export async function probeUrl(target, options) {
  assertProbeUrl(target, options.allowLoopback);
  try {
    const get = await requestOnce('GET', target, options);
    let preflight = null;
    if (options.preflight) {
      try {
        preflight = await requestOnce('OPTIONS', target, options);
      } catch (error) {
        preflight = { error };
      }
    }
    return { get, preflight };
  } catch (error) {
    if (headerOverflow(error)) {
      return { overflow: true, message: error?.cause?.message || error.message };
    }
    throw error;
  }
}
