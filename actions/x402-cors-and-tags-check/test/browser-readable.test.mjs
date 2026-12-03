#!/usr/bin/env node
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import {
  AIOHTTP_HEADER_LIMIT_BYTES,
  CHECKER_VERSION,
  RESEARCH_METHOD,
  SAFE_BUDGET_BYTES,
} from '../lib/constants.mjs';
import { parseArgs } from '../lib/cli.mjs';
import { parseYaml } from '../lib/yaml.mjs';
import {
  allowOriginCoversProbe,
  allowsMethod,
  browserExposableBazaarHeader,
  curlVisibleBazaarHeader,
  evaluateBrowserReadable,
  evaluateChallenge,
  evaluatePreflight,
  paymentRequiredSize,
} from '../lib/rules.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const actionDir = path.resolve(here, '..');
const repoRoot = path.resolve(actionDir, '../..');
const cli = path.join(actionDir, 'bin/check.mjs');
const EM = '\u2014';
const EN = '\u2013';

function bazaarDocument(extra = {}) {
  return {
    x402Version: 2,
    resource: {
      url: 'https://example.com/price',
      tags: extra.tags || ['alpha', 'beta', 'gamma', 'delta', 'epsilon'],
    },
    extensions: {
      bazaar: {
        info: { input: { type: 'http', method: 'GET' }, note: extra.note || 'price' },
        schema: extra.schema === undefined
          ? { type: 'object', properties: { ok: { type: 'boolean' } } }
          : extra.schema,
      },
    },
  };
}

function encode(document) {
  return Buffer.from(JSON.stringify(document), 'utf8').toString('base64');
}

function encodeLength(targetValueBytes) {
  let note = 'x';
  let encoded = '';
  for (let guard = 0; guard < 20000; guard += 1) {
    encoded = encode(bazaarDocument({ note }));
    if (Buffer.byteLength(encoded, 'utf8') >= targetValueBytes) return encoded;
    const gap = targetValueBytes - Buffer.byteLength(encoded, 'utf8');
    note += 'x'.repeat(Math.max(1, Math.ceil(gap * 0.8)));
  }
  throw new Error(`could not reach ${targetValueBytes} header bytes`);
}

function codes(findings) {
  return findings.map((finding) => finding.code);
}

function unitsFile() {
  const dir = mkdtempSync(path.join(tmpdir(), 'x402-v020-'));
  const file = path.join(dir, 'units.json');
  writeFileSync(file, JSON.stringify({
    data: [
      {
        id: 'ku_e31c883cc12e7fd084197e86774fed0e',
        insight: { action: 'Expose PAYMENT-REQUIRED and allow the preflight.' },
        extensions: {
          'neomorphic:fix': { summary: 'Name PAYMENT-REQUIRED in Access-Control-Expose-Headers.' },
        },
      },
      {
        id: 'ku_9bbb376b6e50f81960441e04b9d6b3c2',
        insight: { action: 'Keep PAYMENT-REQUIRED under 8190 bytes.' },
        extensions: { 'neomorphic:fix': { summary: 'Shorten the PAYMENT-REQUIRED header.' } },
      },
    ],
  }));
  return file;
}

function runCli(args) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [cli, ...args]);
    const stdout = [];
    const stderr = [];
    child.stdout.on('data', (chunk) => stdout.push(chunk));
    child.stderr.on('data', (chunk) => stderr.push(chunk));
    child.on('error', reject);
    child.on('close', (status) => resolve({
      status,
      stdout: Buffer.concat(stdout).toString('utf8'),
      stderr: Buffer.concat(stderr).toString('utf8'),
    }));
  });
}

function listen(handler) {
  const server = createServer(handler);
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve(server));
  });
}

test('version, research method, tag cap, and header bands stay compatible', () => {
  assert.equal(CHECKER_VERSION, '0.2.0');
  assert.equal(RESEARCH_METHOD, 'x-twitter-agentic-research v1.7');
  assert.equal(SAFE_BUDGET_BYTES, 6500);
  assert.equal(AIOHTTP_HEADER_LIMIT_BYTES, 8190);
  const five = encode(bazaarDocument());
  const challenge = evaluateChallenge({
    status: 402,
    exposeHeaders: 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    paymentRequired: five,
  });
  assert.deepEqual(challenge.findings, []);
  assert.equal(challenge.tags.length, 5);
  const six = encode(bazaarDocument({ tags: ['a', 'b', 'c', 'd', 'e', 'f'] }));
  assert.ok(codes(evaluateChallenge({
    status: 402,
    exposeHeaders: 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    paymentRequired: six,
  }).findings).includes('tags_over_cap'));
  assert.deepEqual(evaluatePreflight({ status: 204, allowHeaders: 'Content-Type, PAYMENT-SIGNATURE' }), []);
});

test('safe budget warns above 6500 and the 8190 hard limit still fails', () => {
  const atBudget = paymentRequiredSize('a'.repeat(6480));
  assert.equal(atBudget.lineBytes, 6500);
  assert.equal(atBudget.over, false);
  assert.equal(atBudget.overSafeBudget, false);
  assert.equal(atBudget.band, 'pass');
  const warnLine = paymentRequiredSize('a'.repeat(6481));
  assert.equal(warnLine.lineBytes, 6501);
  assert.equal(warnLine.over, false);
  assert.equal(warnLine.band, 'warn');
  const hardPass = paymentRequiredSize('a'.repeat(8170));
  assert.equal(hardPass.lineBytes, 8190);
  assert.equal(hardPass.over, false);
  assert.equal(hardPass.band, 'warn');
  const hardFail = paymentRequiredSize('a'.repeat(8171));
  assert.equal(hardFail.lineBytes, 8191);
  assert.equal(hardFail.over, true);
  assert.equal(hardFail.band, 'fail');
  const warned = evaluateChallenge({
    status: 402,
    exposeHeaders: 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    paymentRequired: 'a'.repeat(6481),
  });
  assert.ok(codes(warned.findings).includes('payment_required_over_safe_budget'));
  assert.equal(codes(warned.findings).includes('payment_required_too_large'), false);
  const failed = evaluateChallenge({
    status: 402,
    exposeHeaders: 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    paymentRequired: 'a'.repeat(8191),
  });
  assert.ok(codes(failed.findings).includes('payment_required_too_large'));
  assert.equal(codes(failed.findings).includes('payment_required_over_safe_budget'), false);
});

test('curl_visible_bazaar_header requires info and schema objects on the 402 header', () => {
  const ready = curlVisibleBazaarHeader({ status: 402, paymentRequired: encode(bazaarDocument()) });
  assert.equal(ready.ok, true);
  assert.equal(ready.info, true);
  assert.equal(ready.schema, true);
  const raw = curlVisibleBazaarHeader({ status: 402, paymentRequired: JSON.stringify(bazaarDocument()) });
  assert.equal(raw.ok, true);
  const missing = curlVisibleBazaarHeader({
    status: 402,
    paymentRequired: encode({ x402Version: 2, resource: { url: 'https://example.com/price', tags: ['a'] } }),
  });
  assert.equal(missing.ok, false);
  assert.equal(missing.reason, 'bazaar_info_or_schema_missing');
  const schemaArray = curlVisibleBazaarHeader({
    status: 402,
    paymentRequired: encode(bazaarDocument({ schema: ['not-an-object'] })),
  });
  assert.equal(schemaArray.ok, false);
  assert.equal(schemaArray.schema, false);
  const infoOnly = {
    x402Version: 2,
    extensions: { bazaar: { info: { method: 'GET' } } },
  };
  assert.equal(curlVisibleBazaarHeader({ status: 402, paymentRequired: encode(infoOnly) }).schema, false);
  assert.equal(curlVisibleBazaarHeader({ status: 200, paymentRequired: encode(bazaarDocument()) }).reason, 'not_402');
  assert.equal(curlVisibleBazaarHeader({ status: 402, paymentRequired: '' }).reason, 'missing_payment_required');
  assert.equal(curlVisibleBazaarHeader({ status: 402, paymentRequired: '%%%' }).reason, 'undecodable');
});

test('browser_exposable_bazaar_header names PAYMENT-REQUIRED and fails a wildcard star', () => {
  assert.equal(browserExposableBazaarHeader('PAYMENT-REQUIRED').ok, true);
  assert.equal(browserExposableBazaarHeader('payment-required, PAYMENT-RESPONSE').ok, true);
  assert.equal(browserExposableBazaarHeader('*, PAYMENT-REQUIRED').ok, true);
  assert.equal(browserExposableBazaarHeader('*, PAYMENT-REQUIRED').wildcard, true);
  const star = browserExposableBazaarHeader('*');
  assert.equal(star.ok, false);
  assert.equal(star.reason, 'wildcard_star_does_not_expose');
  assert.equal(browserExposableBazaarHeader('"*"').reason, 'wildcard_star_does_not_expose');
  const other = browserExposableBazaarHeader('link, per-page, total');
  assert.equal(other.ok, false);
  assert.equal(other.reason, 'payment_required_not_named');
  assert.equal(browserExposableBazaarHeader(null).ok, false);
  assert.equal(browserExposableBazaarHeader('PAYMENT-RESPONSE').ok, false);
});

test('allow origin matches the probe origin or star, and methods require the token GET', () => {
  assert.equal(allowOriginCoversProbe('*', 'https://example.com').ok, true);
  assert.equal(allowOriginCoversProbe(' * ', 'https://example.com').ok, true);
  assert.equal(allowOriginCoversProbe('https://example.com', 'https://example.com').ok, true);
  assert.equal(allowOriginCoversProbe('https://example.com/', 'https://example.com').ok, false);
  assert.equal(allowOriginCoversProbe('https://other.example', 'https://example.com').reason, 'origin_mismatch');
  assert.equal(allowOriginCoversProbe(null, 'https://example.com').reason, 'absent');
  assert.equal(allowsMethod('GET, POST', 'get'), true);
  assert.equal(allowsMethod('get', 'GET'), true);
  assert.equal(allowsMethod('*', 'GET'), false);
  assert.equal(allowsMethod('POST', 'GET'), false);
  assert.equal(allowsMethod(null, 'GET'), false);
});

test('browser_readable_402 is the conjunction and records separate booleans', () => {
  const paymentRequired = encode(bazaarDocument());
  const pass = evaluateBrowserReadable({
    status: 402,
    paymentRequired,
    exposeHeaders: 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    allowOrigin: 'https://example.com',
    probeOrigin: 'https://example.com',
    preflight: {
      status: 204,
      allowHeaders: 'Content-Type, payment-signature',
      allowMethods: 'GET, HEAD, OPTIONS',
      allowOrigin: '*',
    },
  });
  assert.equal(pass.researchMethod, RESEARCH_METHOD);
  assert.equal(pass.curl_visible_bazaar_header, true);
  assert.equal(pass.browser_exposable_bazaar_header, true);
  assert.equal(pass.allow_origin_covers_probe, true);
  assert.equal(pass.preflight_allows_payment_signature, true);
  assert.equal(pass.preflight_allows_get, true);
  assert.equal(pass.preflight_allow_origin_covers_probe, true);
  assert.equal(pass.browser_readable_402, true);
  assert.deepEqual(pass.findings, []);

  const star = evaluateBrowserReadable({
    status: 402,
    paymentRequired,
    exposeHeaders: '*',
    allowOrigin: '*',
    probeOrigin: 'https://example.com',
    preflight: {
      status: 204,
      allowHeaders: 'payment-signature',
      allowMethods: 'GET',
      allowOrigin: '*',
    },
  });
  assert.equal(star.browser_exposable_bazaar_header, false);
  assert.equal(star.browser_readable_402, false);
  assert.equal(star.curl_visible_bazaar_header, true);
  const starFinding = star.findings.find((item) => item.code === 'browser_expose_payment_required_missing');
  assert.equal(starFinding.reason, 'wildcard_star_does_not_expose');
  assert.match(starFinding.message, /fetch\.spec\.whatwg\.org/);
  assert.match(starFinding.message, /credentials mode is include/);

  const noGet = evaluateBrowserReadable({
    status: 402,
    paymentRequired,
    exposeHeaders: 'PAYMENT-REQUIRED',
    allowOrigin: '*',
    probeOrigin: 'https://example.com',
    preflight: {
      status: 204,
      allowHeaders: 'PAYMENT-SIGNATURE',
      allowMethods: '*',
      allowOrigin: 'https://example.com',
    },
  });
  assert.equal(noGet.preflight_allows_get, false);
  assert.equal(noGet.preflight_allows_payment_signature, true);
  assert.ok(codes(noGet.findings).includes('cors_preflight_method_missing'));
  assert.equal(noGet.browser_readable_402, false);

  const skipped = evaluateBrowserReadable({
    status: 402,
    paymentRequired,
    exposeHeaders: 'PAYMENT-REQUIRED',
    allowOrigin: '*',
    probeOrigin: 'https://example.com',
    preflight: null,
  });
  assert.equal(skipped.preflight_allows_get, null);
  assert.equal(skipped.browser_readable_402, false);
  assert.equal(codes(skipped.findings).includes('cors_preflight_method_missing'), false);
});

test('CLI flags stay available and a browser-readable loopback 402 exits 0', async () => {
  const flags = parseArgs([
    '--url', 'https://example.com/price',
    '--spec', 'openapi.json',
    '--units-url', 'https://neomorphic.io/commons/units.json',
    '--units-file', 'units.json',
    '--catalog', 'catalog.json',
    '--origin', 'https://example.com',
    '--timeout-ms', '3000',
    '--no-preflight',
    '--strict',
    '--report-to-commons',
    '--allow-http-loopback',
    '--json',
  ]);
  assert.equal(flags.preflight, false);
  assert.equal(flags.strict, true);
  assert.equal(flags.reportToCommons, true);
  assert.equal(flags.json, true);
  assert.equal(flags.allowLoopback, true);
  assert.equal(flags.origin, 'https://example.com');
  assert.deepEqual(parseArgs(['--help']).urls, []);
  assert.throws(() => parseArgs(['--not-a-flag']), /Unknown argument/);
  const help = spawnSync(process.execPath, [cli, '--help'], { encoding: 'utf8' });
  assert.equal(help.status, 0);
  for (const flag of [
    '--url', '--spec', '--units-url', '--units-file', '--catalog', '--origin',
    '--timeout-ms', '--no-preflight', '--strict', '--report-to-commons',
    '--allow-http-loopback', '--json', '--help',
  ]) {
    assert.match(help.stdout, new RegExp(flag));
  }
  assert.match(help.stdout, /contact@neomorphic\.io/);
  assert.match(help.stdout, /X-Pilot-QA: 1/);
  assert.match(help.stdout, /agent traffic/);
  assert.match(help.stdout, /customer revenue/);
  assert.equal(help.stdout.includes('outside agent traffic'), false);

  const seen = [];
  const paymentRequired = encode(bazaarDocument());
  const server = await listen((request, response) => {
    seen.push({ method: request.method, headers: request.headers });
    if (request.method === 'OPTIONS') {
      response.writeHead(204, {
        'access-control-allow-origin': '*',
        'access-control-allow-headers': 'PAYMENT-SIGNATURE, Content-Type',
        'access-control-allow-methods': 'GET, OPTIONS',
      });
      response.end();
      return;
    }
    response.writeHead(402, {
      'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
      'access-control-allow-origin': 'https://example.com',
      'payment-required': paymentRequired,
    });
    response.end('{}');
  });
  const { port } = server.address();
  const file = unitsFile();
  try {
    const ok = await runCli([
      '--url', `http://127.0.0.1:${port}/price`,
      '--units-file', file,
      '--allow-http-loopback',
      '--json',
      '--timeout-ms', '3000',
      '--origin', 'https://example.com',
    ]);
    assert.equal(ok.status, 0, ok.stderr + ok.stdout);
    const report = JSON.parse(ok.stdout);
    assert.equal(report.version, '0.2.0');
    assert.equal(report.researchMethod, RESEARCH_METHOD);
    assert.equal(report.results[0].browserReadable.browser_readable_402, true);
    assert.equal(report.results[0].browserReadable.curl_visible_bazaar_header, true);
    assert.equal(report.results[0].browserReadable.browser_exposable_bazaar_header, true);
    assert.equal(report.results[0].findings.length, 0);
    assert.ok(seen.some((item) => item.method === 'GET' && item.headers['x-pilot-qa'] === '1'));
    assert.ok(seen.some((item) => item.method === 'OPTIONS' && item.headers['x-pilot-qa'] === '1'));
    const paid = seen.filter((item) => item.headers['payment-signature'] || item.headers.authorization || item.headers.cookie);
    assert.deepEqual(paid, []);
    const skipped = await runCli([
      '--url', `http://127.0.0.1:${port}/price`,
      '--units-file', file,
      '--allow-http-loopback',
      '--json',
      '--no-preflight',
      '--timeout-ms', '3000',
    ]);
    assert.equal(skipped.status, 0, skipped.stdout);
    const skippedReport = JSON.parse(skipped.stdout);
    assert.equal(skippedReport.results[0].browserReadable.browser_readable_402, false);
    assert.equal(skippedReport.results[0].browserReadable.preflight_allows_get, null);
    assert.equal(codes(skippedReport.results[0].findings).includes('cors_preflight_method_missing'), false);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test('CLI fails wildcard expose, missing origin, missing GET, missing bazaar, and tag or size errors', async () => {
  const file = unitsFile();
  const ready = encode(bazaarDocument());
  const cases = {
    '/star': {
      get: { 'access-control-expose-headers': '*', 'access-control-allow-origin': '*', 'payment-required': ready },
      options: { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'payment-signature', 'access-control-allow-methods': 'GET' },
      expect: ['browser_expose_payment_required_missing', 'cors_expose_headers_missing'],
    },
    '/origin': {
      get: { 'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE', 'payment-required': ready },
      options: { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'payment-signature', 'access-control-allow-methods': 'GET' },
      expect: ['cors_allow_origin_missing'],
    },
    '/method': {
      get: { 'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE', 'access-control-allow-origin': '*', 'payment-required': ready },
      options: { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'payment-signature', 'access-control-allow-methods': 'POST' },
      expect: ['cors_preflight_method_missing'],
    },
    '/bazaar': {
      get: {
        'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
        'access-control-allow-origin': '*',
        'payment-required': encode({ x402Version: 2, resource: { url: 'https://example.com/price', tags: ['a'] } }),
      },
      options: { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'payment-signature', 'access-control-allow-methods': 'GET' },
      expect: ['bazaar_header_not_curl_visible'],
    },
    '/tags': {
      get: {
        'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
        'access-control-allow-origin': '*',
        'payment-required': encode(bazaarDocument({ tags: ['a', 'b', 'c', 'd', 'e', 'f'] })),
      },
      options: { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'payment-signature', 'access-control-allow-methods': 'GET' },
      expect: ['tags_over_cap'],
    },
  };
  const server = await listen((request, response) => {
    const route = new URL(request.url, 'http://127.0.0.1').pathname;
    const item = cases[route];
    if (!item) {
      response.writeHead(404);
      response.end();
      return;
    }
    if (request.method === 'OPTIONS') {
      response.writeHead(204, item.options);
      response.end();
      return;
    }
    response.writeHead(402, item.get);
    response.end('{}');
  });
  const { port } = server.address();
  try {
    for (const [route, item] of Object.entries(cases)) {
      const result = await runCli([
        '--url', `http://127.0.0.1:${port}${route}`,
        '--units-file', file,
        '--allow-http-loopback',
        '--json',
        '--timeout-ms', '3000',
        '--origin', 'https://example.com',
      ]);
      assert.equal(result.status, 1, `${route} ${result.stdout}`);
      const report = JSON.parse(result.stdout);
      const found = codes(report.results[0].findings);
      for (const code of item.expect) assert.ok(found.includes(code), `${route} missing ${code}: ${found.join(',')}`);
      assert.equal(report.results[0].browserReadable.browser_readable_402, route === '/tags');
    }
    const warnHeader = encodeLength(6600);
    const warnServer = await listen((request, response) => {
      if (request.method === 'OPTIONS') {
        response.writeHead(204, {
          'access-control-allow-origin': '*',
          'access-control-allow-headers': 'payment-signature',
          'access-control-allow-methods': 'GET',
        });
        response.end();
        return;
      }
      response.writeHead(402, {
        'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
        'access-control-allow-origin': '*',
        'payment-required': warnHeader,
      });
      response.end('{}');
    });
    const warnPort = warnServer.address().port;
    try {
      const warned = await runCli([
        '--url', `http://127.0.0.1:${warnPort}/warn`,
        '--units-file', file,
        '--allow-http-loopback',
        '--json',
        '--timeout-ms', '3000',
      ]);
      assert.equal(warned.status, 0, warned.stdout);
      const warnedReport = JSON.parse(warned.stdout);
      assert.ok(codes(warnedReport.results[0].findings).includes('payment_required_over_safe_budget'));
      assert.equal(warnedReport.results[0].http.headerBand, 'warn');
      assert.equal(warnedReport.results[0].browserReadable.browser_readable_402, true);
      const strict = await runCli([
        '--url', `http://127.0.0.1:${warnPort}/warn`,
        '--units-file', file,
        '--allow-http-loopback',
        '--json',
        '--strict',
        '--timeout-ms', '3000',
      ]);
      assert.equal(strict.status, 1, strict.stdout);
    } finally {
      await new Promise((resolve) => warnServer.close(resolve));
    }
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test('action metadata and public copy stay within the publication rules', () => {
  const action = parseYaml(readFileSync(path.join(actionDir, 'action.yml'), 'utf8'));
  assert.equal(action.name, 'x402 CORS and tags check');
  assert.equal(action.runs.using, 'composite');
  assert.ok(action.description.length <= 125, action.description.length);
  assert.match(action.description, /8190/);
  assert.match(action.description, /browser-readable/);
  const skill = readFileSync(path.join(repoRoot, 'skills/x402-cors-and-tags-check/SKILL.md'), 'utf8');
  assert.match(skill, /^  version: "0\.2\.0"$/m);
  assert.match(skill, /x-twitter-agentic-research v1\.7/);
  assert.match(skill, /curl_visible_bazaar_header/);
  assert.match(skill, /browser_exposable_bazaar_header/);
  assert.match(skill, /browser_readable_402/);
  assert.match(skill, /contact@neomorphic\.io/);
  const files = [];
  function walk(dir) {
    for (const name of readdirSync(dir)) {
      const abs = path.join(dir, name);
      if (statSync(abs).isDirectory()) walk(abs);
      else files.push(abs);
    }
  }
  walk(actionDir);
  files.push(path.join(repoRoot, 'skills/x402-cors-and-tags-check/SKILL.md'));
  for (const file of files) {
    const text = readFileSync(file, 'utf8');
    assert.equal(text.includes(EM), false, file);
    assert.equal(text.includes(EN), false, file);
    assert.equal(text.includes('abuse' + '@'), false, file);
    assert.equal(text.includes('Neomorphic ' + 'LLC'), false, file);
  }
});
