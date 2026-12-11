import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { EVENT_NAME, OUTPUT_KEYS, normalizeUrlList, run } from '../src/budget.mjs';
import { classifyUrl } from '../src/http.mjs';
import {
  COMPACT_REFERENCE,
  WIRE_CHECK_URL,
  bloatGrade,
  estimatedTokens,
  measureToolsArray,
  parseRpcMessages,
  selectRpcMessage,
} from '../src/measure.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const liveSecret = ['sk', 'live', 'abcdefghij'].join('_');

function tool(name, pad) {
  return `{"name":"${name}","description":"${'x'.repeat(pad)}"}`;
}

function sizedTools(target) {
  const prefix = '[{"name":"pad","description":"';
  const suffix = '"}]';
  const pad = target - Buffer.byteLength(prefix + suffix);
  if (pad < 1) throw new Error(`target too small: ${target}`);
  const array = `${prefix}${'a'.repeat(pad)}${suffix}`;
  if (Buffer.byteLength(array) !== target) throw new Error('sized tools drifted');
  return array;
}

function rpc(id, result) {
  return JSON.stringify({ jsonrpc: '2.0', id, result });
}

function listen(handler) {
  const server = createServer((req, res) => {
    handler(req, res).catch((error) => {
      if (res.headersSent || res.writableEnded) return;
      res.writeHead(500, { 'content-type': 'text/plain' });
      res.end(String(error?.message || 'error'));
    });
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve(server));
  });
}

function readReq(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on('data', (chunk) => chunks.push(chunk));
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

function send(res, status, body, headers = {}) {
  const payload = Buffer.from(body);
  res.writeHead(status, {
    'content-type': 'application/json; charset=utf-8',
    'content-length': String(payload.length),
    ...headers,
  });
  res.end(payload);
}

function base(port, path) {
  return `http://127.0.0.1:${port}${path}`;
}

async function localRuntime(maxChargeUsd) {
  return createRuntime({ forceLocal: true, ignoreEnvLimit: true, maxChargeUsd });
}

function initBody(version, name = 'fixture') {
  return rpc(1, {
    protocolVersion: version,
    capabilities: { tools: {} },
    serverInfo: { name, version: '0.0.1' },
  });
}

async function handle(port, calls, req, res) {
  const url = new URL(req.url, `http://127.0.0.1:${port}`);
  const raw = await readReq(req);
  let message = null;
  if (raw) {
    try {
      message = JSON.parse(raw);
    } catch {
      message = null;
    }
  }
  calls.push({
    path: url.pathname,
    method: message?.method || null,
    version: req.headers['mcp-protocol-version'] || null,
    session: req.headers['mcp-session-id'] || null,
    accept: req.headers.accept || null,
    cursor: message?.params?.cursor || null,
    offered: message?.params?.protocolVersion || null,
  });
  const path = url.pathname;

  if (path === '/loop') {
    res.writeHead(302, { location: `http://127.0.0.1:${port}/loop` });
    res.end();
    return;
  }
  if (path === '/redirect-private') {
    res.writeHead(302, { location: 'http://169.254.169.254/latest' });
    res.end();
    return;
  }
  if (path === '/redirect') {
    res.writeHead(302, { location: `http://127.0.0.1:${port}/ok` });
    res.end();
    return;
  }
  if (path === '/hang' || (path === '/notify-hang' && message?.method === 'notifications/initialized')) {
    return;
  }
  if (path === '/big') {
    send(res, 200, 'x'.repeat(200));
    return;
  }
  if (path === '/bad-utf8') {
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(Buffer.from([0xff, 0xfe, 0xfd]));
    return;
  }
  if (message?.method === 'notifications/initialized') {
    res.writeHead(202);
    res.end();
    return;
  }
  if (message?.method === 'tools/call') {
    send(res, 500, rpc(message.id, {}));
    return;
  }
  if (path === '/deny') {
    send(res, 401, JSON.stringify({ jsonrpc: '2.0', id: 1, error: { code: -32001, message: 'login' } }));
    return;
  }
  if (path === '/retry' && message?.method === 'initialize') {
    if (message.params.protocolVersion !== '2025-06-18') {
      send(res, 200, JSON.stringify({
        jsonrpc: '2.0',
        id: 1,
        error: { code: -32602, message: 'Unsupported protocol version' },
      }));
      return;
    }
    send(res, 200, initBody('2025-06-18', 'retry-server'));
    return;
  }
  if (path === '/plain-error' && message?.method === 'initialize') {
    send(res, 200, JSON.stringify({ jsonrpc: '2.0', id: 1, error: { code: -32000, message: 'nope' } }));
    return;
  }
  if (message?.method === 'initialize') {
    const headers = path === '/session' ? { 'mcp-session-id': 'sess-1' } : {};
    if (path === '/sse') {
      const payload = initBody('2025-11-25', 'sse-server');
      res.writeHead(200, { 'content-type': 'text/event-stream', 'cache-control': 'no-cache', ...headers });
      res.end(`event: message\ndata: ${payload}\n\n`);
      return;
    }
    send(res, 200, initBody('2025-11-25', path === '/cafe' ? 'cafe-server' : 'fixture'), headers);
    return;
  }
  if (path === '/session' && req.headers['mcp-session-id'] !== 'sess-1') {
    send(res, 400, JSON.stringify({ jsonrpc: '2.0', id: message?.id ?? null, error: { code: -32000, message: 'session' } }));
    return;
  }
  if (path === '/pay') {
    send(res, 402, '{"error":"payment_required"}');
    return;
  }
  if (path === '/secret-error') {
    send(res, 200, JSON.stringify({
      jsonrpc: '2.0',
      id: message?.id ?? 2,
      error: { code: -32000, message: `bad ${liveSecret}` },
    }));
    return;
  }
  if (path === '/rpc-error') {
    send(res, 200, JSON.stringify({
      jsonrpc: '2.0',
      id: message?.id ?? 2,
      error: { code: -32601, message: 'tools/list missing' },
    }));
    return;
  }
  if (message?.method !== 'tools/list') {
    send(res, 404, '{"error":"missing"}');
    return;
  }

  const grade = path.match(/^\/grade\/(\d+)$/);
  if (grade) {
    send(res, 200, `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":${sizedTools(Number(grade[1]))}}}`);
    return;
  }
  if (path === '/empty') {
    send(res, 200, rpc(message.id, { tools: [] }));
    return;
  }
  if (path === '/cafe') {
    send(res, 200, `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":[{"name":"café"}]}}`);
    return;
  }
  if (path === '/sse') {
    const payload = `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":[{"name":"a"}]}}`;
    res.writeHead(200, { 'content-type': 'text/event-stream' });
    res.end(`event: message\ndata: ${payload}\n\n`);
    return;
  }
  if (path === '/pages') {
    if (!message.params?.cursor) {
      const tools = `[${tool('a', 10)},${tool('b', 50)}]`;
      send(res, 200, `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":${tools},"nextCursor":"page-2"}}`);
      return;
    }
    const tools = `[${tool('c', 30)}]`;
    send(res, 200, `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":${tools}}}`);
    return;
  }
  if (path === '/repeat') {
    const tools = `[${tool('a', 4)}]`;
    send(res, 200, `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":${tools},"nextCursor":"loop"}}`);
    return;
  }
  if (path === '/top') {
    const tools = [tool('aa', 10), tool('cc', 80), tool('bb', 80), tool('dd', 40), tool('ee', 20), tool('ff', 1)];
    send(res, 200, `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":[${tools.join(',')}]}}`);
    return;
  }
  const tools = `[${tool('search', 12)}]`;
  send(res, 200, `{"jsonrpc":"2.0","id":${message.id},"result":{"tools":${tools}}}`);
}

describe('token math and exact bytes', () => {
  it('rounds bytes up to tokens and grades the published cuts', () => {
    assert.equal(estimatedTokens(0), 0);
    assert.equal(estimatedTokens(1), 1);
    assert.equal(estimatedTokens(4), 1);
    assert.equal(estimatedTokens(5), 2);
    assert.equal(bloatGrade(0), 'compact');
    assert.equal(bloatGrade(4_000), 'compact');
    assert.equal(bloatGrade(4_001), 'moderate');
    assert.equal(bloatGrade(12_000), 'moderate');
    assert.equal(bloatGrade(12_001), 'bloated');
    assert.equal(Math.ceil(16_000 / 4), 4_000);
    assert.equal(Math.ceil(16_001 / 4), 4_001);
    assert.equal(Math.ceil(48_000 / 4), 12_000);
    assert.equal(Math.ceil(48_001 / 4), 12_001);
  });

  it('counts the tools array bytes, including whitespace and multibyte names', () => {
    const spaced = '{"jsonrpc":"2.0","id":2,"result":{"tools":[ {"name":"a"} ]}}';
    const spacedTools = measureToolsArray(spaced);
    assert.equal(spacedTools.bytes, Buffer.byteLength('[ {"name":"a"} ]'));
    assert.equal(spacedTools.tools[0].name, 'a');

    const cafe = '{"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"café"}]}}';
    const cafeTools = measureToolsArray(cafe);
    const raw = '{"name":"café"}';
    assert.equal(cafeTools.tools[0].bytes, Buffer.byteLength(raw));
    assert.ok(cafeTools.tools[0].bytes > raw.length);
    assert.equal(cafeTools.tools[0].name, 'café');
    assert.equal(cafeTools.bytes, Buffer.byteLength(`[${raw}]`));
  });

  it('reads a JSON-RPC result out of an SSE frame without counting the frame', () => {
    const payload = '{"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"a"}]}}';
    const sse = `event: message\ndata: ${payload}\n\n: keep\n\n`;
    const messages = parseRpcMessages(sse);
    assert.equal(messages.length, 1);
    assert.equal(messages[0].json, payload);
    assert.equal(selectRpcMessage(messages, '2').value.result.tools[0].name, 'a');
    assert.equal(measureToolsArray(messages[0].json).bytes, Buffer.byteLength('[{"name":"a"}]'));
    assert.equal(parseRpcMessages('data: {bad'), null);
    assert.deepEqual(parseRpcMessages('not json'), []);
    assert.deepEqual(parseRpcMessages(''), []);
  });
});

describe('guards', () => {
  it('rejects private, loopback, metadata, and non-HTTPS URLs before a probe', () => {
    assert.equal(classifyUrl('not a url').reason, 'invalid_url');
    assert.equal(classifyUrl('https://user:secret@example.com/mcp').reason, 'credentials_in_url');
    assert.equal(classifyUrl('http://example.com/mcp').reason, 'https_required');
    assert.equal(classifyUrl('https://127.0.0.1/mcp').reason, 'loopback_blocked');
    assert.equal(classifyUrl('https://[::1]/mcp').reason, 'loopback_blocked');
    assert.equal(classifyUrl('http://2130706433/mcp').reason, 'loopback_blocked');
    assert.equal(classifyUrl('https://10.1.2.3/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://192.168.1.9/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://172.16.0.1/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://169.254.169.254/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://100.64.0.1/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://metadata.google.internal/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://printer.local/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://db.internal/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://[fc00::1]/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://[fe80::1]/mcp').reason, 'private_host');
    assert.equal(classifyUrl('https://[::ffff:169.254.169.254]/mcp').reason, 'private_host');
    assert.equal(classifyUrl('http://127.0.0.1/mcp', { allowLoopback: true }).ok, true);
    assert.equal(classifyUrl('https://10.1.2.3/mcp', { allowLoopback: true }).reason, 'private_host');
  });

  it('drops blank and duplicate URLs and caps the batch at 50', () => {
    const capped = normalizeUrlList([
      ' https://example.com/mcp ',
      'https://example.com/mcp#one',
      '',
      ...Array.from({ length: 50 }, (_, index) => `https://example.com/${index}`),
    ]);
    assert.equal(capped.accepted.length, 50);
    assert.equal(capped.dropped, 1);
  });
});

describe('measurement and billing', () => {
  it('measures SSE and JSON catalogs, forwards the session, and bills only successes', async () => {
    const calls = [];
    let port = 0;
    const server = await listen((req, res) => handle(port, calls, req, res));
    port = server.address().port;
    try {
      const runtime = await localRuntime();
      await run({
        urls: [
          base(port, '/ok'),
          base(port, '/session'),
          base(port, '/sse'),
          base(port, '/cafe'),
          base(port, '/empty'),
          base(port, '/deny'),
          base(port, '/pay'),
          `http://127.0.0.1:${port}/ok#dup`,
          base(port, '/ok'),
        ],
      }, runtime, { allowLoopback: true });

      const billed = runtime.dataset.filter((item) => item.charged);
      assert.equal(billed.length, 5);
      assert.equal(runtime.charges.length, 5);
      assert.equal(runtime.totalChargedUsd(), 0.025);
      assert.ok(runtime.charges.every((charge) => charge.eventName === EVENT_NAME));
      assert.ok(calls.every((call) => call.method !== 'tools/call'));
      assert.ok(calls.every((call) => call.accept.includes('application/json') && call.accept.includes('text/event-stream')));

      const sessionCalls = calls.filter((call) => call.path === '/session' && call.method === 'tools/list');
      assert.equal(sessionCalls.length, 1);
      assert.equal(sessionCalls[0].session, 'sess-1');
      assert.equal(sessionCalls[0].version, '2025-11-25');
      const sessionRow = runtime.dataset.find((item) => item.url.endsWith('/session'));
      assert.equal(sessionRow.charged, true);
      assert.equal(sessionRow.server_name, 'fixture');
      assert.equal(sessionRow.protocol_version, '2025-11-25');
      assert.equal(sessionRow.compact_reference, COMPACT_REFERENCE);
      assert.equal(sessionRow.wire_check, WIRE_CHECK_URL);
      assert.match(sessionRow.action, /3-tool reference/);
      assert.equal(sessionRow.ok, true);

      const sse = runtime.dataset.find((item) => item.url.endsWith('/sse'));
      assert.equal(sse.tools_list_bytes, Buffer.byteLength('[{"name":"a"}]'));
      assert.equal(sse.server_name, 'sse-server');
      assert.equal(sse.estimated_tokens, Math.ceil(sse.tools_list_bytes / 4));

      const cafe = runtime.dataset.find((item) => item.url.endsWith('/cafe'));
      assert.equal(cafe.largest_tools[0].name, 'café');
      assert.ok(cafe.largest_tools[0].bytes > '{"name":"café"}'.length);

      const empty = runtime.dataset.find((item) => item.url.endsWith('/empty'));
      assert.equal(empty.tool_count, 0);
      assert.equal(empty.tools_list_bytes, 2);
      assert.equal(empty.estimated_tokens, 1);
      assert.equal(empty.bloat_grade, 'compact');
      assert.equal(empty.charged, true);

      const denied = runtime.dataset.find((item) => item.url.endsWith('/deny'));
      assert.equal(denied.error, 'auth_required');
      assert.equal(denied.charged, false);
      assert.equal(calls.filter((call) => call.path === '/deny' && call.method === 'tools/list').length, 0);

      const unpaid = runtime.dataset.find((item) => item.url.endsWith('/pay'));
      assert.equal(unpaid.error, 'payment_required');
      assert.equal(unpaid.charged, false);
      assert.equal(runtime.dataset.filter((item) => item.url.endsWith('/ok')).length, 1);
    } finally {
      server.closeAllConnections?.();
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('grades the token boundaries from the raw tools array', async () => {
    await withServerFixture(async (port, runtime) => {
      await run({
        urls: [16000, 16001, 48000, 48001].map((size) => base(port, `/grade/${size}`)),
      }, runtime, { allowLoopback: true });
      const grades = Object.fromEntries(runtime.dataset.map((item) => [item.tools_list_bytes, item.bloat_grade]));
      assert.deepEqual(grades, {
        16000: 'compact',
        16001: 'moderate',
        48000: 'moderate',
        48001: 'bloated',
      });
      for (const item of runtime.dataset) {
        assert.equal(item.estimated_tokens, Math.ceil(item.tools_list_bytes / 4));
        assert.equal(item.charged, true);
      }
      assert.equal(runtime.totalChargedUsd(), 0.02);
    });
  });

  it('sums paginated catalogs and keeps the five largest tool objects', async () => {
    await withServerFixture(async (port, runtime) => {
      await run({ urls: [base(port, '/pages'), base(port, '/top')] }, runtime, { allowLoopback: true });
      const pages = runtime.dataset.find((item) => item.url.endsWith('/pages'));
      const page1 = `[${tool('a', 10)},${tool('b', 50)}]`;
      const page2 = `[${tool('c', 30)}]`;
      assert.equal(pages.tool_count, 3);
      assert.equal(pages.page_count, 2);
      assert.equal(pages.tools_list_bytes, Buffer.byteLength(page1) + Buffer.byteLength(page2));
      assert.equal(pages.largest_tools[0].name, 'b');
      assert.equal(pages.charged, true);

      const top = runtime.dataset.find((item) => item.url.endsWith('/top'));
      assert.deepEqual(top.largest_tools.map((item) => item.name), ['bb', 'cc', 'dd', 'ee', 'aa']);
      assert.equal(top.largest_tools.length, 5);
      assert.equal(top.tool_count, 6);
      assert.equal(top.largest_tools[0].bytes, top.largest_tools[1].bytes);
      assert.ok(top.largest_tools[0].name < top.largest_tools[1].name);
    });
  });

  it('retries the protocol version and does not retry an unrelated initialize error', async () => {
    const calls = [];
    let port = 0;
    const server = await listen((req, res) => handle(port, calls, req, res));
    port = server.address().port;
    try {
      const runtime = await localRuntime();
      await run({ urls: [base(port, '/retry'), base(port, '/plain-error')] }, runtime, { allowLoopback: true });
      const offered = calls.filter((call) => call.path === '/retry' && call.method === 'initialize').map((call) => call.offered);
      assert.deepEqual(offered, ['2025-11-25', '2025-06-18']);
      const listed = calls.find((call) => call.path === '/retry' && call.method === 'tools/list');
      assert.equal(listed.version, '2025-06-18');
      const row = runtime.dataset.find((item) => item.url.endsWith('/retry'));
      assert.equal(row.server_name, 'retry-server');
      assert.equal(row.protocol_version, '2025-06-18');
      assert.equal(row.charged, true);
      const plain = runtime.dataset.find((item) => item.url.endsWith('/plain-error'));
      assert.equal(plain.error, 'initialize_failed');
      assert.equal(plain.charged, false);
      assert.equal(calls.filter((call) => call.path === '/plain-error' && call.method === 'initialize').length, 1);
    } finally {
      server.closeAllConnections?.();
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('follows a same-host redirect and stops a private redirect', async () => {
    const calls = [];
    let port = 0;
    const server = await listen((req, res) => handle(port, calls, req, res));
    port = server.address().port;
    try {
      const runtime = await localRuntime();
      await run({
        urls: [base(port, '/redirect'), base(port, '/redirect-private'), base(port, '/loop')],
      }, runtime, { allowLoopback: true });
      const moved = runtime.dataset.find((item) => item.url.endsWith('/redirect'));
      assert.equal(moved.charged, true);
      assert.equal(moved.final_url, base(port, '/ok'));
      assert.equal(calls.filter((call) => call.path === '/redirect').length, 1);
      const blocked = runtime.dataset.find((item) => item.url.endsWith('/redirect-private'));
      assert.equal(blocked.error, 'private_host');
      assert.equal(blocked.charged, false);
      assert.equal(calls.filter((call) => call.path === '/redirect-private').length, 1);
      const loop = runtime.dataset.find((item) => item.url.endsWith('/loop'));
      assert.equal(loop.error, 'too_many_redirects');
      assert.equal(loop.charged, false);
      assert.ok(calls.filter((call) => call.path === '/loop').length <= 6);
    } finally {
      server.closeAllConnections?.();
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('times out, rejects oversized and invalid bodies, and still bills after a hung notification', async () => {
    await withServerFixture(async (port, runtime) => {
      await assert.rejects(
        () => run({ urls: [base(port, '/hang')] }, runtime, { allowLoopback: true, timeoutMs: 300 }),
        /Empty run is free/,
      );
      assert.equal(runtime.dataset[0].error, 'timeout');
      assert.equal(runtime.charges.length, 0);
    });

    await withServerFixture(async (port, runtime) => {
      await run({ urls: [base(port, '/notify-hang')] }, runtime, {
        allowLoopback: true,
        timeoutMs: 2_000,
        notifyTimeoutMs: 200,
      });
      assert.equal(runtime.dataset[0].charged, true);
      assert.equal(runtime.charges.length, 1);
    });

    await withServerFixture(async (port, runtime) => {
      await assert.rejects(
        () => run({ urls: [base(port, '/big'), base(port, '/bad-utf8')] }, runtime, {
          allowLoopback: true,
          maxBytes: 64,
        }),
        /Empty run is free/,
      );
      assert.equal(runtime.dataset.find((item) => item.url.endsWith('/big')).error, 'response_too_large');
      assert.equal(runtime.dataset.find((item) => item.url.endsWith('/bad-utf8')).error, 'invalid_utf8');
      assert.equal(runtime.charges.length, 0);
    });
  });

  it('does not bill an incomplete cursor, a tools/list error, or a secret-bearing detail', async () => {
    await withServerFixture(async (port, runtime) => {
      await assert.rejects(
        () => run({
          urls: [base(port, '/repeat'), base(port, '/rpc-error'), base(port, '/secret-error')],
        }, runtime, { allowLoopback: true }),
        /Empty run is free/,
      );
      assert.equal(runtime.charges.length, 0);
      assert.equal(runtime.dataset.find((item) => item.url.endsWith('/repeat')).error, 'incomplete_list');
      assert.equal(runtime.dataset.find((item) => item.url.endsWith('/rpc-error')).error, 'tools_list_failed');
      const secret = runtime.dataset.find((item) => item.url.endsWith('/secret-error'));
      assert.equal(secret.charged, false);
      assert.match(secret.error_detail, /\[redacted-secret\]/);
      assert.equal(secret.error_detail.includes(liveSecret), false);
    });
  });

  it('refuses private DNS answers and stores no credential from the input URL', async () => {
    const runtime = await localRuntime();
    let lookups = 0;
    let fetched = 0;
    await assert.rejects(
      () => run({
        urls: [
          'https://user:secret@example.com/mcp',
          'http://example.com/plain',
          'https://10.1.2.3/mcp',
          'https://public.example/mcp',
          'not a url',
        ],
      }, runtime, {
        lookupImpl: async () => {
          lookups += 1;
          return [{ address: '1.2.3.4', family: 4 }, { address: '10.0.0.1', family: 4 }];
        },
        fetchImpl: async () => {
          fetched += 1;
          throw new Error('should not fetch');
        },
      }),
      /Empty run is free/,
    );
    assert.equal(lookups, 1);
    assert.equal(fetched, 0);
    assert.equal(runtime.charges.length, 0);
    assert.equal(runtime.totalChargedUsd(), 0);
    const text = JSON.stringify(runtime.dataset);
    assert.equal(text.includes('secret'), false);
    assert.deepEqual(runtime.dataset.map((item) => item.error).sort(), [
      'credentials_in_url',
      'https_required',
      'invalid_url',
      'private_host',
      'private_host',
    ].sort());
  });

  it('charges nothing and fails when every URL is invalid or the cap cannot buy one server', async () => {
    const runtime = await localRuntime();
    await assert.rejects(
      () => run({ urls: ['   ', 'http://example.com/plain'] }, runtime),
      /Empty run is free/,
    );
    assert.equal(runtime.charges.length, 0);
    assert.equal(runtime.dataset.length, 1);

    await withServerFixture(async (port) => {
      const capped = await localRuntime(0.004);
      await assert.rejects(
        () => run({ urls: [base(port, '/ok')] }, capped, { allowLoopback: true }),
        /Empty run is free/,
      );
      assert.equal(capped.charges.length, 0);
      assert.equal(capped.dataset.length, 0);
      assert.equal(capped.totalChargedUsd(), 0);
    });
  });

  it('stops after the single server the cap can buy', async () => {
    await withServerFixture(async (port) => {
      const runtime = await localRuntime(0.005);
      await run({
        urls: [base(port, '/ok'), base(port, '/empty')],
      }, runtime, { allowLoopback: true });
      assert.equal(runtime.dataset.length, 1);
      assert.equal(runtime.dataset[0].charged, true);
      assert.equal(runtime.charges.length, 1);
      assert.equal(runtime.totalChargedUsd(), 0.005);
    });
  });

  it('measures a singular url and does not also bill the trial default', async () => {
    await withServerFixture(async (port) => {
      const runtime = await localRuntime();
      await run({
        url: base(port, '/ok'),
        urls: ['https://agents.samedaydesk.com/mcp/compact'],
      }, runtime, { allowLoopback: true });
      assert.equal(runtime.dataset.length, 1);
      assert.equal(runtime.dataset[0].ok, true);
      assert.equal(runtime.dataset[0].charged, true);
      assert.match(runtime.dataset[0].url, /\/ok$/);
      assert.equal(runtime.charges.length, 1);
      assert.equal(runtime.charges[0].eventName, 'server-measured');
      assert.equal(runtime.totalChargedUsd(), 0.005);
    });
  });
});

describe('actor manifest', () => {
  it('ships a zero-start price file, a Node 22 image, and clean public copy', async () => {
    const actor = JSON.parse(await readFile(join(actorDir, '.actor/actor.json'), 'utf8'));
    const pricing = JSON.parse(await readFile(join(actorDir, '.actor/pay_per_event.json'), 'utf8'));
    const dataset = JSON.parse(await readFile(join(actorDir, '.actor/dataset_schema.json'), 'utf8'));
    const input = JSON.parse(await readFile(join(actorDir, '.actor/input_schema.json'), 'utf8'));
    const dockerfile = await readFile(join(actorDir, 'Dockerfile'), 'utf8');
    assert.equal(actor.actorSpecification, 1);
    assert.equal(actor.name, 'mcp-tool-budget');
    assert.equal(actor.version, '0.1');
    assert.equal(actor.meta.generatedBy, 'Cursor with Grok 4.7');
    assert.equal(actor.usesStandbyMode, false);
    assert.equal(dockerfile.startsWith('FROM apify/actor-node:22\n'), true);
    assert.deepEqual(Object.keys(pricing), ['server-measured']);
    for (const name of ['actor-start', 'apify-actor-start', 'apify-default-dataset-item']) {
      assert.equal(Object.hasOwn(pricing, name), false, name);
    }
    assert.equal(pricing['server-measured'].eventPriceUsd, 0.005);
    assert.equal(pricing['server-measured'].isPrimaryEvent, true);
    assert.equal(pricing['server-measured'].isOneTimeEvent, false);
    assert.match(pricing['server-measured'].eventDescription, /\$0\.005/);
    assert.match(pricing['server-measured'].eventDescription, /empty run/i);
    assert.equal(dataset.views.overview.display.component, 'table');
    assert.equal(dataset.fields.additionalProperties, false);
    assert.deepEqual(dataset.fields.required, OUTPUT_KEYS);
    assert.equal(input.properties.urls.maxItems, 50);
    assert.deepEqual(input.properties.urls.prefill, [
      'https://agents.samedaydesk.com/mcp/compact',
    ]);
    assert.equal(input.properties.url.prefill, 'https://agents.samedaydesk.com/mcp/compact');
    for (const file of ['src/budget.mjs', 'src/mcp.mjs', 'src/main.mjs']) {
      const source = await readFile(join(actorDir, file), 'utf8');
      assert.equal(source.includes('actor-start'), false, file);
      assert.equal(source.includes('apify-default-dataset-item'), false, file);
      assert.equal(source.includes('mcp-x402-wire-auditor'), false, file);
      assert.equal(source.includes('ai-web-markdown'), false, file);
    }
    const banned = ['\u2014', '\u2013'];
    for (const file of await walk(actorDir)) {
      const text = await readFile(file, 'utf8');
      for (const token of banned) assert.equal(text.includes(token), false, `${file} contains a dash`);
      if (file.startsWith(join(actorDir, 'src')) && file.endsWith('.mjs')) {
        for (const match of text.matchAll(/from '([^']+)'/g)) {
          const spec = match[1];
          assert.ok(spec.startsWith('./') || spec.startsWith('node:') || spec === 'apify', `${file} imports ${spec}`);
        }
      }
    }
    const readme = await readFile(join(actorDir, 'README.md'), 'utf8');
    assert.match(readme, /^## What does MCP Tool Budget do\?\n\nCount the tools an MCP server loads before the first message\./);
    assert.match(readme, /\$0\.005/);
    assert.match(readme, /Empty run, no charge/);
    assert.match(readme, /server-measured/);
    assert.match(readme, /actor-start/);
    assert.match(readme, /apify-actor-start/);
    assert.match(readme, /apify-default-dataset-item/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/mcp\/compact/);
    assert.match(readme, /https:\/\/neomorphic\.io\/lab\/wire-check/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/try\/read/);
    const exampleTokens = Number(readme.match(/"estimated_tokens": (\d+)/)[1]);
    assert.ok(exampleTokens > 15_000);
    assert.match(readme, /"bloat_grade": "bloated"/);
    assert.equal(readme.includes('$0.01'), false);
    assert.equal(readme.startsWith('# '), false);
  });
});

describe('entrypoint', () => {
  it('exits 0 after a billed local server and fails a free empty run', async () => {
    const calls = [];
    let port = 0;
    const server = await listen((req, res) => handle(port, calls, req, res));
    port = server.address().port;
    const storage = await mkdtemp(join(tmpdir(), 'mcp-tool-budget-'));
    const failed = await mkdtemp(join(tmpdir(), 'mcp-tool-budget-fail-'));
    try {
      const success = await runMain({ urls: [base(port, '/ok')] }, storage);
      assert.equal(success.code, 0, success.stderr);
      const items = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
      assert.equal(items[0].charged, true);
      assert.equal(items[0].ok, true);
      assert.equal(items[0].wire_check, WIRE_CHECK_URL);
      assert.equal(items[0].compact_reference, COMPACT_REFERENCE);
      assert.ok(items[0].tool_count >= 1);
      const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      assert.deepEqual(charges.map((charge) => charge.eventName), ['server-measured']);
      assert.equal(charges[0].usd, 0.005);

      const empty = await runMain({ urls: ['https://10.1.2.3/mcp'] }, failed);
      assert.notEqual(empty.code, 0);
      const emptyCharges = JSON.parse(await readFile(join(failed, 'datasets/default/charges.json'), 'utf8'));
      assert.deepEqual(emptyCharges, []);
    } finally {
      server.closeAllConnections?.();
      await new Promise((resolve) => server.close(resolve));
      await rm(storage, { recursive: true, force: true });
      await rm(failed, { recursive: true, force: true });
    }
  });
});

async function withServerFixture(fn) {
  const calls = [];
  let port = 0;
  const server = await listen((req, res) => handle(port, calls, req, res));
  port = server.address().port;
  try {
    const runtime = await localRuntime();
    await fn(port, runtime, calls);
  } finally {
    server.closeAllConnections?.();
    await new Promise((resolve) => server.close(resolve));
  }
}

function runMain(input, storageDir, extraEnv = {}) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, ['src/main.mjs'], {
      cwd: actorDir,
      env: {
        ...process.env,
        APIFY_IS_AT_HOME: '',
        ACTOR_ALLOW_LOOPBACK: '1',
        ACTOR_INPUT_JSON: JSON.stringify(input),
        ACTOR_LOCAL_STORAGE_DIR: storageDir,
        ACTOR_MAX_TOTAL_CHARGE_USD: '',
        ...extraEnv,
      },
    });
    let stderr = '';
    child.stderr.on('data', (chunk) => {
      stderr += chunk;
    });
    child.on('exit', (code) => resolve({ code, stderr }));
  });
}

async function walk(dir, out = []) {
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    if (entry.name === 'node_modules' || entry.name === 'storage' || entry.name === 'package-lock.json') continue;
    const path = join(dir, entry.name);
    if (entry.isDirectory()) await walk(path, out);
    else out.push(path);
  }
  return out;
}
