import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { mkdtempSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { CORS_UNIT_ID, HEADER_SIZE_UNIT_ID } from '../actions/x402-cors-and-tags-check/lib/constants.mjs';
import { compareCatalog } from '../actions/x402-cors-and-tags-check/lib/catalog.mjs';
import { execute, parseArgs } from '../actions/x402-cors-and-tags-check/lib/cli.mjs';
import { validateEnvelope } from '../actions/x402-cors-and-tags-check/lib/commons-candidate.mjs';
import { checkOpenApi } from '../actions/x402-cors-and-tags-check/lib/openapi.mjs';
import {
  checkTags,
  decodePaymentRequired,
  evaluateChallenge,
  evaluatePreflight,
  missingExposedHeaders,
  paymentRequiredSize,
} from '../actions/x402-cors-and-tags-check/lib/rules.mjs';
import { attachUnits, findTagCapUnit } from '../actions/x402-cors-and-tags-check/lib/units.mjs';
import { parseYaml } from '../actions/x402-cors-and-tags-check/lib/yaml.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const actionDir = path.join(root, 'actions/x402-cors-and-tags-check');
const cli = path.join(actionDir, 'bin/check.mjs');
const five = 'eyJ4NDAyVmVyc2lvbiI6MiwicmVzb3VyY2UiOnsidXJsIjoiaHR0cHM6Ly9leGFtcGxlLmNvbS9wcmljZSIsInRhZ3MiOlsiYWxwaGEiLCJiZXRhIiwiZ2FtbWEiLCJkZWx0YSIsImVwc2lsb24iXX19';
const six = 'eyJ4NDAyVmVyc2lvbiI6MiwicmVzb3VyY2UiOnsidXJsIjoiaHR0cHM6Ly9leGFtcGxlLmNvbS9wcmljZSIsInRhZ3MiOlsiYWxwaGEiLCJiZXRhIiwiZ2FtbWEiLCJkZWx0YSIsImVwc2lsb24iLCJ6ZXRhIl19fQ==';

function unitsFile(extra = []) {
  const dir = mkdtempSync(path.join(tmpdir(), 'x402-units-'));
  const file = path.join(dir, 'units.json');
  const data = [
    {
      id: CORS_UNIT_ID,
      insight: { action: 'Expose PAYMENT-REQUIRED and PAYMENT-RESPONSE, allow PAYMENT-SIGNATURE in preflight, and answer OPTIONS with 2xx.' },
      extensions: {
        'neomorphic:title': 'Browser buyers cannot see your x402 price: PAYMENT-REQUIRED is not exposed by CORS',
        'neomorphic:fix': {
          summary: 'Expose PAYMENT-REQUIRED and PAYMENT-RESPONSE, allow PAYMENT-SIGNATURE in preflight, and answer OPTIONS with 2xx.',
          steps: ['Name both headers in Access-Control-Expose-Headers.'],
        },
        'neomorphic:sources': [{ kind: 'issue', url: 'https://github.com/x402-foundation/x402/issues/3808' }],
      },
    },
    {
      id: HEADER_SIZE_UNIT_ID,
      insight: { action: 'Keep the encoded PAYMENT-REQUIRED header under 8 KB.' },
      extensions: {
        'neomorphic:fix': {
          summary: 'Keep the encoded PAYMENT-REQUIRED header under 8 KB. Trim Bazaar input and output examples to one representative item and keep the schema; move long examples to your OpenAPI.',
          steps: ['Shorten extensions.bazaar examples until each route is under 8,190 bytes.'],
        },
        'neomorphic:sources': [{ kind: 'issue', url: 'https://github.com/x402-foundation/x402/issues/3803' }],
      },
    },
    ...extra,
  ];
  writeFileSync(file, JSON.stringify({ data }));
  return file;
}

function codes(findings) {
  return findings.map((finding) => finding.code);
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

test('expose header names are case-insensitive and a wildcard does not count', () => {
  assert.deepEqual(missingExposedHeaders('payment-required, PAYMENT-RESPONSE').missing, []);
  assert.deepEqual(missingExposedHeaders('link, per-page, total').missing, ['PAYMENT-REQUIRED', 'PAYMENT-RESPONSE']);
  assert.deepEqual(missingExposedHeaders('*').missing, ['PAYMENT-REQUIRED', 'PAYMENT-RESPONSE']);
  assert.equal(missingExposedHeaders('*').wildcard, true);
  assert.deepEqual(missingExposedHeaders(null).missing, ['PAYMENT-REQUIRED', 'PAYMENT-RESPONSE']);
});

test('tag rules match the bazaar cap, ASCII set, length, and case-insensitive duplicates', () => {
  assert.deepEqual(checkTags(['a', 'b', 'c', 'd', 'e']), []);
  assert.deepEqual(checkTags(undefined), []);
  assert.ok(codes(checkTags(['a', 'b', 'c', 'd', 'e', 'f'])).includes('tags_over_cap'));
  assert.ok(codes(checkTags('nope')).includes('tags_not_array'));
  assert.ok(codes(checkTags(['Weather', 'weather'])).includes('tag_duplicate'));
  assert.ok(codes(checkTags([''])).includes('tag_invalid'));
  assert.ok(codes(checkTags(['café'])).includes('tag_invalid'));
  assert.ok(codes(checkTags(['a'.repeat(33)])).includes('tag_invalid'));
  assert.deepEqual(checkTags(['a'.repeat(32)]), []);
  assert.deepEqual(checkTags([' ']), []);
});

test('header size fails above 8190 value bytes or a reconstructed line above 8190', () => {
  const under = paymentRequiredSize('a'.repeat(8170));
  assert.equal(under.valueBytes, 8170);
  assert.equal(under.lineBytes, 8190);
  assert.equal(under.over, false);
  const lineOver = paymentRequiredSize('a'.repeat(8171));
  assert.equal(lineOver.valueBytes, 8171);
  assert.equal(lineOver.lineBytes, 8191);
  assert.equal(lineOver.over, true);
  const valueOver = paymentRequiredSize('a'.repeat(8191));
  assert.equal(valueOver.over, true);
  const challenge = evaluateChallenge({
    status: 402,
    exposeHeaders: 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    paymentRequired: 'a'.repeat(8191),
  });
  assert.ok(codes(challenge.findings).includes('payment_required_too_large'));
  assert.ok(codes(challenge.findings).includes('payment_required_undecodable'));
});

test('decoded resource.tags and CORS misses are both reported', () => {
  const decoded = decodePaymentRequired(six);
  assert.equal(decoded.resource.tags.length, 6);
  const challenge = evaluateChallenge({
    status: 402,
    exposeHeaders: 'link, per-page, total',
    paymentRequired: six,
  });
  assert.ok(codes(challenge.findings).includes('cors_expose_headers_missing'));
  assert.ok(codes(challenge.findings).includes('tags_over_cap'));
  const pass = evaluateChallenge({
    status: 402,
    exposeHeaders: 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    paymentRequired: five,
  });
  assert.deepEqual(pass.findings, []);
  assert.equal(pass.tags.length, 5);
});

test('preflight requires a 2xx allow list and rejects a paid OPTIONS', () => {
  assert.deepEqual(evaluatePreflight({ status: 204, allowHeaders: 'Content-Type, PAYMENT-SIGNATURE' }), []);
  assert.ok(codes(evaluatePreflight({ status: 200, allowHeaders: '' })).includes('cors_preflight_allow_missing'));
  assert.ok(codes(evaluatePreflight({ status: 402, allowHeaders: '' })).includes('preflight_requires_payment'));
  assert.equal(evaluatePreflight({ status: 404, allowHeaders: '' })[0].severity, 'warning');
});

test('OpenAPI pass and fail fixtures cite the same rules', () => {
  const pass = checkOpenApi(JSON.parse(readFileSync(path.join(actionDir, 'examples/openapi-pass.json'), 'utf8')), 'pass');
  assert.deepEqual(pass, []);
  const fail = checkOpenApi(JSON.parse(readFileSync(path.join(actionDir, 'examples/openapi-fail.json'), 'utf8')), 'fail');
  assert.ok(codes(fail).includes('openapi_cors_expose_missing'));
  assert.ok(codes(fail).includes('openapi_preflight_allow_missing'));
  assert.ok(codes(fail).includes('openapi_tags_over_cap'));
});

test('YAML OpenAPI block style parses and a remote ref is not treated as a pass', () => {
  const parsed = parseYaml(`
openapi: 3.0.3
info:
  title: Example
  version: "1"
paths:
  /price:
    get:
      responses:
        "402":
          description: |
            payment required
          headers:
            Access-Control-Expose-Headers:
              schema:
                type: string
              example: "PAYMENT-REQUIRED, PAYMENT-RESPONSE"
            Access-Control-Allow-Headers:
              schema:
                type: string
              example: "PAYMENT-SIGNATURE, Content-Type"
`);
  assert.equal(parsed.paths['/price'].get.responses['402'].description, 'payment required');
  const findings = checkOpenApi(parsed, 'yaml');
  assert.deepEqual(findings, []);
  assert.deepEqual(parseYaml('{a: 1, b: [true, "x"]}'), { a: 1, b: [true, 'x'] });
  assert.throws(() => parseYaml('alias: *name\n'), /anchors, aliases, and tags are refused/);
  const remote = checkOpenApi({
    paths: { '/price': { get: { responses: { 402: { $ref: 'https://example.com/response.json' } } } } },
  }, 'remote');
  assert.ok(codes(remote).includes('openapi_cors_expose_missing'));
});

test('action metadata parses and the description stays within the Marketplace field length', () => {
  const action = parseYaml(readFileSync(path.join(actionDir, 'action.yml'), 'utf8'));
  assert.equal(action.name, 'x402 CORS and tags check');
  assert.equal(action.runs.using, 'composite');
  assert.ok(action.description.length <= 125, action.description.length);
  assert.match(action.description, /8190/);
  const workflow = parseYaml(readFileSync(path.join(actionDir, 'examples/workflow.yml'), 'utf8'));
  assert.equal(workflow.jobs.check['runs-on'], 'ubuntu-latest');
});

test('units resolver cites the pinned ids and does not invent a tag unit', () => {
  const file = unitsFile();
  const records = JSON.parse(readFileSync(file, 'utf8')).data;
  assert.equal(findTagCapUnit(records), null);
  const findings = [
    { severity: 'error', code: 'cors_expose_headers_missing' },
    { severity: 'error', code: 'payment_required_too_large' },
    { severity: 'error', code: 'tags_over_cap' },
  ];
  const attached = attachUnits(findings, records);
  assert.equal(attached.findings[0].unit.id, CORS_UNIT_ID);
  assert.match(attached.findings[0].unit.fixSummary, /PAYMENT-SIGNATURE/);
  assert.equal(attached.findings[1].unit.id, HEADER_SIZE_UNIT_ID);
  assert.equal(attached.findings[2].unit, null);
  assert.match(attached.findings[2].unitNote, /No Commons unit/);
  const withTag = unitsFile([{
    id: 'ku_test_tag_cap',
    insight: { summary: 'resource.tags has more than 5 entries in the bazaar extension' },
    extensions: { 'neomorphic:fix': { summary: 'Shrink resource.tags to at most 5.' } },
  }]);
  const tagRecords = JSON.parse(readFileSync(withTag, 'utf8')).data;
  assert.equal(findTagCapUnit(tagRecords).id, 'ku_test_tag_cap');
});

test('catalog drift compares the resource URL and ignores a trailing slash', () => {
  const doc = { items: [{ resource: 'https://Seller.example/price/', tags: ['a', 'b', 'c', 'd', 'e'] }] };
  assert.deepEqual(compareCatalog('https://seller.example/price', ['a', 'b', 'c', 'd', 'e'], doc), []);
  const drift = compareCatalog('https://seller.example/price', ['a', 'b', 'c', 'd', 'e', 'f'], doc);
  assert.equal(drift[0].code, 'catalog_tag_drift');
  assert.equal(compareCatalog('https://seller.example/other', [], doc)[0].code, 'catalog_miss');
});

test('CLI exits 0 on a passing loopback 402 and 1 when expose headers and tags fail', async () => {
  const file = unitsFile();
  const passHeader = {
    'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    'payment-required': five,
  };
  const failHeader = {
    'access-control-expose-headers': 'link, per-page, total',
    'payment-required': six,
  };
  const seen = [];
  const server = createServer((request, response) => {
    seen.push({ method: request.method, headers: request.headers });
    if (request.url === '/pass') {
      if (request.method === 'OPTIONS') {
        response.writeHead(204, { 'access-control-allow-headers': 'PAYMENT-SIGNATURE, Content-Type' });
        response.end();
        return;
      }
      response.writeHead(402, passHeader);
      response.end('{}');
      return;
    }
    if (request.method === 'OPTIONS') {
      response.writeHead(204, { 'access-control-allow-headers': 'content-type' });
      response.end();
      return;
    }
    response.writeHead(402, failHeader);
    response.end('{}');
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address();
  const passUrl = `http://127.0.0.1:${port}/pass`;
  const failUrl = `http://127.0.0.1:${port}/fail`;
  try {
    const ok = await runCli(['--url', passUrl, '--units-file', file, '--allow-http-loopback', '--json', '--timeout-ms', '3000']);
    assert.equal(ok.status, 0, ok.stderr + ok.stdout);
    const okReport = JSON.parse(ok.stdout);
    assert.equal(okReport.results[0].http.status, 402);
    assert.equal(okReport.results[0].findings.length, 0);
    const bad = await runCli(['--url', failUrl, '--units-file', file, '--allow-http-loopback', '--json', '--timeout-ms', '3000']);
    assert.equal(bad.status, 1, bad.stdout);
    const badReport = JSON.parse(bad.stdout);
    const badCodes = codes(badReport.results[0].findings);
    assert.ok(badCodes.includes('cors_expose_headers_missing'));
    assert.ok(badCodes.includes('tags_over_cap'));
    assert.ok(badCodes.includes('cors_preflight_allow_missing'));
    assert.equal(badReport.results[0].findings.find((item) => item.code === 'cors_expose_headers_missing').unit.id, CORS_UNIT_ID);
    const sent = seen.filter((item) => item.headers['payment-signature'] || item.headers.authorization || item.headers.cookie);
    assert.deepEqual(sent, []);
    const usage = spawnSync(process.execPath, [cli], { encoding: 'utf8' });
    assert.equal(usage.status, 2);
    const help = spawnSync(process.execPath, [cli, '--help'], { encoding: 'utf8' });
    assert.equal(help.status, 0);
    assert.match(help.stdout, /contact@neomorphic.io/);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
});

test('execute reads a local spec and a caller catalog without fetching units', async () => {
  const file = unitsFile();
  const report = await execute({
    urls: [],
    specs: [path.join(actionDir, 'examples/openapi-fail.json')],
    unitsUrl: 'https://neomorphic.io/commons/units.json',
    unitsFile: file,
    catalog: '',
    origin: 'https://example.com',
    timeoutMs: 1000,
    preflight: true,
    strict: false,
    json: true,
    allowLoopback: false,
  });
  assert.equal(report.ok, false);
  assert.equal(report.units.status, null);
  assert.ok(report.units.records >= 2);
  assert.ok(report.errorCount >= 3);
});

test('public copy has no em dash, en dash, or other-brand legal name', () => {
  const roots = [actionDir, path.join(root, 'skills/neomorphic-lab-doctor')];
  const files = [];
  function walk(dir) {
    for (const name of readdirSync(dir)) {
      const abs = path.join(dir, name);
      if (statSync(abs).isDirectory()) walk(abs);
      else files.push(abs);
    }
  }
  for (const dir of roots) walk(dir);
  const result = path.join(root, 'RESULT.md');
  try {
    if (statSync(result).isFile()) files.push(result);
  } catch {
    // RESULT.md is written after the checker. The scan includes it once it exists.
  }
  assert.ok(files.length > 5);
  for (const file of files) {
    const text = readFileSync(file, 'utf8');
    assert.equal(text.includes('\u2014'), false, file);
    assert.equal(text.includes('\u2013'), false, file);
    assert.equal(text.includes('Neomorphic' + ' LLC'), false, file);
  }
});

test('installed skill copy matches the action CLI byte for byte', () => {
  function filesUnder(dir, base = dir) {
    const out = [];
    for (const name of readdirSync(dir)) {
      const abs = path.join(dir, name);
      if (statSync(abs).isDirectory()) out.push(...filesUnder(abs, base));
      else out.push(path.relative(base, abs));
    }
    return out.sort();
  }
  const vendor = path.join(root, 'skills/neomorphic-lab-doctor/scripts/vendor');
  const canonicalFiles = [
    ...filesUnder(path.join(actionDir, 'bin')).map((name) => path.join('bin', name)),
    ...filesUnder(path.join(actionDir, 'lib')).map((name) => path.join('lib', name)),
  ].sort();
  assert.deepEqual(filesUnder(vendor), canonicalFiles);
  for (const relative of canonicalFiles) {
    const left = readFileSync(path.join(actionDir, relative));
    const right = readFileSync(path.join(vendor, relative));
    assert.equal(createHash('sha256').update(left).digest('hex'), createHash('sha256').update(right).digest('hex'), relative);
  }
  const skill = readFileSync(path.join(root, 'skills/neomorphic-lab-doctor/SKILL.md'), 'utf8');
  assert.match(skill, /^name: neomorphic-lab-doctor$/m);
  assert.doesNotMatch(skill, /metadata:\n(?:.*\n)*?  internal: true/);
  assert.equal(parseArgs(['--help']).help, true);
});

test('report to commons is off unless asked and never invents a matched unit', async () => {
  assert.equal(parseArgs([]).reportToCommons, false);
  const help = spawnSync(process.execPath, [cli, '--help'], { encoding: 'utf8' });
  assert.match(help.stdout, /--report-to-commons/);
  const file = unitsFile();
  const base = {
    urls: [],
    unitsUrl: 'https://neomorphic.io/commons/units.json',
    unitsFile: file,
    catalog: '',
    origin: 'https://example.com',
    timeoutMs: 1000,
    preflight: true,
    strict: false,
    json: true,
    allowLoopback: false,
    now: new Date('2026-12-03T00:00:00Z'),
  };
  const quiet = await execute({
    ...base,
    specs: [path.join(actionDir, 'examples/openapi-fail.json')],
    reportToCommons: false,
  });
  assert.equal(Object.hasOwn(quiet, 'commonsCandidates'), false);
  const flagged = await execute({
    ...base,
    specs: [path.join(actionDir, 'examples/openapi-fail.json')],
    reportToCommons: true,
  });
  const envelope = flagged.commonsCandidates;
  assert.equal(envelope.publish, false);
  assert.equal(envelope.network_write, false);
  assert.deepEqual(validateEnvelope(envelope), []);
  const codes = envelope.units.map((unit) => unit.extensions['neomorphic:signature'].code);
  assert.ok(codes.includes('openapi_tags_over_cap'));
  assert.equal(codes.includes('openapi_cors_expose_missing'), false);
  assert.equal(envelope.units.every((unit) => unit.extensions['neomorphic:author'].kind === 'unsigned'), true);
  const passed = await execute({
    ...base,
    specs: [path.join(actionDir, 'examples/openapi-pass.json')],
    reportToCommons: true,
  });
  assert.equal(passed.ok, true);
  assert.deepEqual(passed.commonsCandidates.units, []);
  const skill = readFileSync(path.join(root, 'skills/x402-cors-and-tags-check/SKILL.md'), 'utf8');
  const front = skill.match(/^---\n([\s\S]+?)\n---\n/);
  assert.match(front[1], /^name: x402-cors-and-tags-check$/m);
  assert.match(front[1], /^description: .+/m);
  assert.match(front[1], /^license: MIT$/m);
  assert.match(front[1], /^  author: neomorphic$/m);
  assert.doesNotMatch(front[1], /internal:/);
  assert.equal(skill.includes('\u2014'), false);
  assert.equal(skill.includes('\u2013'), false);
  assert.match(skill, /contact@neomorphic\.io/);
});
