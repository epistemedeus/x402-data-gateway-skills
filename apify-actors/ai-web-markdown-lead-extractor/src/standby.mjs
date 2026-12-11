import { randomUUID } from 'node:crypto';
import { createServer } from 'node:http';
import { run } from './extract.mjs';

const GUARD_ERRORS = new Set([
  'private_host',
  'loopback_blocked',
  'invalid_url',
  'credentials_in_url',
  'https_required',
]);

export function resolveStandbyPort(env = process.env) {
  const raw = env.ACTOR_WEB_SERVER_PORT || env.APIFY_CONTAINER_PORT;
  if (raw == null || String(raw).trim() === '') return 4321;
  const port = Number(raw);
  if (!Number.isInteger(port) || port < 0 || port > 65535) return 4321;
  return port;
}

function wantsMarkdown(req) {
  const accept = String(req.headers.accept || '');
  return accept.split(',').some((part) => part.split(';')[0].trim().toLowerCase() === 'text/markdown');
}

function sendJson(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'content-length': Buffer.byteLength(payload),
  });
  res.end(payload);
}

function sendText(res, status, body, contentType) {
  const payload = Buffer.from(String(body));
  res.writeHead(status, {
    'content-type': contentType,
    'content-length': payload.length,
  });
  res.end(payload);
}

function readBody(req, maxBytes) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    let settled = false;
    const fail = (error) => {
      if (settled) return;
      settled = true;
      reject(error);
    };
    req.on('data', (chunk) => {
      if (settled) return;
      size += chunk.length;
      if (size > maxBytes) {
        fail(new Error('body_too_large'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      if (settled) return;
      settled = true;
      resolve(Buffer.concat(chunks).toString('utf8'));
    });
    req.on('error', fail);
  });
}

function hasTarget(input) {
  const url = typeof input?.url === 'string' && input.url.trim();
  const urls = Array.isArray(input?.urls) && input.urls.some((item) => String(item ?? '').trim());
  return Boolean(url || urls);
}

function sendResult(req, res, items) {
  if (wantsMarkdown(req)) {
    const markdown = items.map((item) => item.markdown || '').filter((part) => part.trim()).join('\n\n');
    sendText(res, 200, markdown, 'text/markdown; charset=utf-8');
    return;
  }
  if (items.length === 1) {
    sendJson(res, 200, items[0]);
    return;
  }
  sendJson(res, 200, {
    items,
    chargedCount: items.filter((item) => item.charged).length,
  });
}

export async function handleStandbyRequest(req, res, context) {
  const requestUrl = new URL(req.url || '/', 'http://127.0.0.1');
  const pathname = requestUrl.pathname || '/';
  if (req.method === 'GET' && pathname === '/' && req.headers['x-apify-container-server-readiness-probe'] != null) {
    sendText(res, 200, 'ok\n', 'text/plain; charset=utf-8');
    return;
  }
  if (pathname !== '/') {
    sendJson(res, 404, { error: 'not_found', charged: false });
    return;
  }
  if (req.method !== 'GET' && req.method !== 'POST') {
    sendJson(res, 405, { error: 'method_not_allowed', charged: false });
    return;
  }

  let input = {};
  if (req.method === 'GET') {
    const target = requestUrl.searchParams.get('url');
    if (target == null) {
      sendJson(res, 200, { ok: true, ready: true, charged: false });
      return;
    }
    if (!target.trim()) {
      sendJson(res, 400, { error: 'invalid_url', charged: false });
      return;
    }
    input = { url: target };
  } else {
    let raw = '';
    try {
      raw = await readBody(req, 1_000_000);
    } catch {
      sendJson(res, 400, { error: 'body_too_large', charged: false });
      return;
    }
    if (!raw.trim()) {
      sendJson(res, 400, { error: 'url_required', charged: false });
      return;
    }
    try {
      input = JSON.parse(raw);
    } catch {
      sendJson(res, 400, { error: 'invalid_json', charged: false });
      return;
    }
    if (!input || typeof input !== 'object' || Array.isArray(input) || !hasTarget(input)) {
      sendJson(res, 400, { error: 'url_required', charged: false });
      return;
    }
  }

  try {
    const result = await run(input, context.runtime, {
      allowLoopback: context.allowLoopback === true,
      fetchImpl: context.fetchImpl,
      chargeKeyPrefix: randomUUID(),
    });
    sendResult(req, res, result.items);
  } catch (error) {
    const items = Array.isArray(error?.items) ? error.items : [];
    if (items.length > 0 && items.every((item) => GUARD_ERRORS.has(item.error))) {
      sendJson(res, 400, { error: items[0].error, charged: false, items });
      return;
    }
    sendJson(res, 422, { error: 'extraction_failed', charged: false, items });
  }
}

export function startStandbyServer(runtime, options = {}) {
  const port = options.port ?? resolveStandbyPort(options.env);
  const server = createServer((req, res) => {
    handleStandbyRequest(req, res, {
      runtime,
      allowLoopback: options.allowLoopback === true,
      fetchImpl: options.fetchImpl,
    }).catch((error) => {
      runtime.log?.error?.(error instanceof Error ? error.message : 'Standby request failed');
      if (res.headersSent || res.writableEnded) return;
      sendJson(res, 500, { error: 'server_error', charged: false });
    });
  });
  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port, () => {
      const address = server.address();
      const bound = address && typeof address === 'object' ? address.port : port;
      runtime.log?.info?.(`Standby HTTP listening on ${bound}`);
      resolve(server);
    });
  });
}
