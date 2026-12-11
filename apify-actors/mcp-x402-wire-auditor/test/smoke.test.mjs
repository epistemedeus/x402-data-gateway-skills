import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { normalizeUrlList, OUTPUT_KEYS, run } from '../src/audit.mjs';
import { badgeUrlFor, WIRE_CHECK_URL } from '../src/repair.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const PAYMENT = '{"accepts":["exact"]}';
const GOOD_PAYMENT = JSON.stringify({
  accepts: ['exact'],
  extensions: { bazaar: { info: { input: { type: 'http', method: 'GET' } } } },
});

function listen(handler) {
  const server = createServer(handler);
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve(server));
  });
}

function send(res, status, body, headers = {}) {
  res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', ...headers });
  res.end(body);
}

function goodServer(req, res) {
  const path = new URL(req.url, 'http://127.0.0.1').pathname;
  if (path === '/.well-known/ai-catalog.json') {
    send(res, 200, JSON.stringify({
      specVersion: '0.9',
      host: { displayName: 'Acme' },
      entries: [{ identifier: 'acme.mcp', type: 'mcp', url: 'https://acme.example/mcp' }],
    }));
    return;
  }
  if (path === '/mcp/server-card') {
    send(res, 200, JSON.stringify({
      name: 'Acme',
      url: 'https://acme.example/mcp',
      tools: [{ name: 'search', annotations: { readOnlyHint: true, destructiveHint: false } }],
    }));
    return;
  }
  if (path === '/.well-known/agent-card.json') {
    send(res, 200, JSON.stringify({ name: 'Acme Agent', url: 'https://acme.example' }));
    return;
  }
  if (path === '/.well-known/agent-registration.json') {
    send(res, 200, JSON.stringify({ registrations: [{ agentId: '1', agentRegistry: 'eip155:8453:0x1' }] }));
    return;
  }
  if (path === '/v1/paid') {
    send(res, 402, '{"error":"payment_required"}', {
      'payment-required': GOOD_PAYMENT,
      'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    });
    return;
  }
  send(res, 404, '{"error":"missing"}');
}

function textLlms(body, headers) {
  return (_req, res) => {
    res.writeHead(200, { 'content-type': 'text/plain; charset=utf-8', ...headers });
    res.end(body);
  };
}

function sizedHost(llms) {
  return (req, res) => {
    const path = new URL(req.url, 'http://127.0.0.1').pathname;
    if (path === '/llms.txt') {
      llms(req, res);
      return;
    }
    goodServer(req, res);
  };
}

function badServer(req, res) {
  const path = new URL(req.url, 'http://127.0.0.1').pathname;
  if (path === '/.well-known/ai-catalog.json') {
    send(res, 200, JSON.stringify({
      specVersion: '0.9',
      host: { displayName: `Acme ${String.fromCharCode(0x202A)}Hidden` },
      entries: [{ identifier: 'acme.mcp', type: 'mcp', url: 'http://127.0.0.1:9/mcp' }],
    }));
    return;
  }
  if (path === '/mcp/server-card') {
    send(res, 200, JSON.stringify({
      name: 'Acme Local',
      transport: 'stdio',
      command: 'npx',
      args: ['-y', 'acme-mcp'],
      tools: [
        { name: 'write', annotations: { readOnlyHint: true, destructiveHint: true } },
        { name: 'bare' },
      ],
    }));
    return;
  }
  if (path === '/paid' || path === '/huge') {
    const value = path === '/huge' ? JSON.stringify({ pad: 'a'.repeat(8300) }) : PAYMENT;
    send(res, 402, '{}', {
      'payment-required': value,
      'access-control-expose-headers': '*',
    });
    return;
  }
  send(res, 404, '{"error":"missing"}');
}

async function localRuntime(maxChargeUsd) {
  return createRuntime({
    forceLocal: true,
    ignoreEnvLimit: maxChargeUsd == null,
    maxChargeUsd,
  });
}

describe('mcp x402 wire auditor', () => {
  it('scores a clean host at 100 and a broken host at 55', async () => {
    const good = await listen(goodServer);
    const bad = await listen(badServer);
    try {
      const goodBase = `http://127.0.0.1:${good.address().port}`;
      const badBase = `http://127.0.0.1:${bad.address().port}`;
      const runtime = await localRuntime();
      await run({
        urls: [`${goodBase}/v1/paid`, `${badBase}/paid`, `${badBase}/huge`, 'http://example.com/plain', 'https://192.168.1.9/x'],
      }, runtime, { allowLoopback: true });
      const clean = runtime.dataset.find((item) => item.url === `${goodBase}/v1/paid`);
      assert.equal(clean.score, 100);
      assert.equal(clean.grade, 'A');
      assert.equal(clean.checks.aiCatalog.specVersion, '0.9');
      assert.equal(clean.checks.aiCatalog.validEntries, 1);
      assert.equal(clean.checks.mcpServerCard.ok, true);
      assert.equal(clean.checks.mcpServerCard.hasSpecVersion, false);
      assert.equal(clean.checks.a2aAgentCard.ok, true);
      assert.equal(clean.checks.erc8004Registration.registrations, 1);
      assert.equal(clean.checks.x402.ok, true);
      assert.equal(clean.checks.x402.corsExposesPaymentHeaders, true);
      assert.equal(clean.checks.x402.bazaarPresent, true);
      assert.equal(clean.checks.x402.paymentRequiredLineBytes, Buffer.byteLength(`PAYMENT-REQUIRED: ${GOOD_PAYMENT}\r\n`));
      assert.equal(clean.blockerCount, 0);
      assert.equal(clean.repairUsd, null);
      assert.equal(clean.repair.failures.length, 0);
      assert.equal(clean.repair.recommended.usd, 100);
      assert.equal(clean.repair.recommended.offerId, 'keep_it_working');
      assert.equal(clean.repairName, 'Keep it working');
      assert.equal(clean.badgeUrl, badgeUrlFor(`${goodBase}/v1/paid`));
      assert.equal(clean.wireCheckUrl, WIRE_CHECK_URL);
      assert.match(clean.fixSnippets.express, /Access-Control-Expose-Headers/);
      assert.equal(clean.fixSnippets.repairUrl, 'https://samedaydesk.com');
      assert.equal(clean.fixSnippets.labUrl, 'https://neomorphic.io/lab/wire-check');
      assert.equal(JSON.stringify(clean).includes(GOOD_PAYMENT), false);
      assert.equal(JSON.stringify(clean).includes(PAYMENT), false);

      const broken = runtime.dataset.find((item) => item.url === `${badBase}/paid`);
      assert.equal(broken.score, 55);
      assert.equal(broken.grade, 'D');
      assert.equal(broken.checks.x402.corsExposesPaymentHeaders, false);
      assert.equal(broken.checks.x402.bazaarPresent, false);
      assert.equal(broken.repairUsd, 999);
      assert.equal(broken.repair.recommended.offerId, 'agent_storefront');
      assert.equal(broken.repairCheckoutUrl, 'https://samedaydesk.com/care/buy?offer=agent_storefront');
      assert.equal(broken.badgeUrl, badgeUrlFor(`${badBase}/paid`));
      const repairCodes = broken.repair.failures.map((failure) => failure.code);
      assert.ok(repairCodes.includes('a2a_invalid_or_missing_card'));
      assert.ok(repairCodes.includes('mcp_missing_readonly_hint'));
      assert.ok(repairCodes.includes('cors_missing_payment_required'));
      assert.ok(repairCodes.includes('x402_missing_bazaar_extension'));
      assert.ok(repairCodes.includes('chatgpt_bidi_or_control_char'));
      assert.ok(repairCodes.includes('chatgpt_command_mcp_detected'));
      assert.ok(repairCodes.includes('chatgpt_localhost_url'));
      assert.equal(repairCodes.filter((code) => code === 'mcp_missing_readonly_hint').length, 1);
      const codes = broken.checks.chatGptPreflight.blockers.map((blocker) => blocker.code);
      assert.ok(codes.includes('chatgpt_bidi_or_control_char'));
      assert.ok(codes.includes('chatgpt_command_mcp_detected'));
      assert.ok(codes.includes('chatgpt_missing_readonly_hint'));
      assert.ok(codes.includes('chatgpt_contradictory_safety_hints'));
      assert.ok(codes.includes('chatgpt_localhost_url'));

      const huge = runtime.dataset.find((item) => item.url === `${badBase}/huge`);
      assert.equal(huge.checks.x402.over8190, true);
      assert.equal(huge.checks.x402.over6500, true);
      assert.equal(huge.checks.x402.ok, false);
      assert.ok(huge.checks.x402.paymentRequiredLineBytes > 8190);
      assert.equal(huge.repairUsd, 999);
      const hugeCodes = huge.repair.failures.map((failure) => failure.code);
      assert.ok(hugeCodes.includes('x402_header_overflow_8192'));
      assert.ok(hugeCodes.includes('x402_header_over_6500'));

      const plain = runtime.dataset.find((item) => item.url.startsWith('http://example.com'));
      assert.equal(plain.error, 'https_required');
      assert.equal(plain.charged, false);
      assert.equal(plain.repairUsd, null);
      assert.equal(plain.wireCheckUrl, WIRE_CHECK_URL);
      assert.equal(plain.badgeUrl, badgeUrlFor(plain.url));
      assert.equal(runtime.dataset.find((item) => item.url.includes('192.168.1.9')).charged, false);
      assert.deepEqual(runtime.charges.map((charge) => charge.eventName), [
        'host-audited',
        'host-audited',
        'host-audited',
      ]);
      assert.equal(runtime.totalChargedUsd(), 0.015);
      const schema = JSON.parse(await readFile(join(actorDir, '.actor/dataset_schema.json'), 'utf8'));
      assert.deepEqual(Object.keys(schema.fields.properties), OUTPUT_KEYS);
      for (const item of runtime.dataset) {
        assert.deepEqual(Object.keys(item), OUTPUT_KEYS);
      }
    } finally {
      await new Promise((resolve) => good.close(resolve));
      await new Promise((resolve) => bad.close(resolve));
    }
  });

  it('keeps a clean score when the ChatGPT preflight is off and honors the spending cap', async () => {
    const good = await listen(goodServer);
    try {
      const base = `http://127.0.0.1:${good.address().port}`;
      const open = await localRuntime();
      await run({
        urls: [`${base}/v1/paid`],
        checkChatGptPreflight: false,
        includeFixSnippets: false,
      }, open, { allowLoopback: true });
      assert.equal(open.dataset[0].score, 100);
      assert.equal(open.dataset[0].fixSnippets, null);
      assert.equal(open.dataset[0].checks.chatGptPreflight.enabled, false);

      const capped = await localRuntime(0.005);
      await run({ urls: [`${base}/v1/paid`, `${base}/v1/other`] }, capped, { allowLoopback: true });
      assert.equal(capped.dataset.length, 1);
      assert.equal(capped.dataset[0].charged, true);
      assert.equal(capped.totalChargedUsd(), 0.005);
      assert.deepEqual(capped.charges.map((charge) => charge.eventName), ['host-audited']);
    } finally {
      await new Promise((resolve) => good.close(resolve));
    }
  });

  it('passes a compact or exact llms.txt, fails one over 100,000 bytes, and leaves a missing file on presence', async () => {
    const compact = await listen(sizedHost(textLlms(Buffer.alloc(10585, 0x61), { 'content-length': '10585' })));
    const exact = await listen(sizedHost(textLlms(Buffer.alloc(100000, 0x61), { 'content-length': '100000' })));
    const over = await listen(sizedHost(textLlms(Buffer.alloc(135734, 0x61), { 'content-length': '135734' })));
    const chunked = await listen(sizedHost((req, res) => {
      const payload = Buffer.alloc(135734, 0x61);
      res.writeHead(200, { 'content-type': 'text/plain; charset=utf-8' });
      res.write(payload.subarray(0, 60000));
      res.write(payload.subarray(60000));
      res.end();
    }));
    const declared = 400000;
    const capped = await listen(sizedHost((req, res) => {
      res.on('error', () => {});
      req.on('aborted', () => {});
      res.writeHead(200, {
        'content-type': 'text/plain; charset=utf-8',
        'content-length': String(declared),
      });
      const chunk = Buffer.alloc(16384, 0x62);
      let sent = 0;
      const write = () => {
        if (res.destroyed || res.writableEnded) return;
        while (sent < declared) {
          const size = Math.min(chunk.length, declared - sent);
          const ok = res.write(size === chunk.length ? chunk : chunk.subarray(0, size));
          sent += size;
          if (!ok) {
            res.once('drain', write);
            return;
          }
        }
        if (!res.destroyed) res.end();
      };
      write();
    }));
    const missing = await listen(sizedHost((req, res) => {
      res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' });
      res.end('missing');
    }));
    const servers = [compact, exact, over, chunked, capped, missing];
    try {
      const url = (server, path) => `http://127.0.0.1:${server.address().port}${path}`;
      const runtime = await localRuntime();
      await run({
        urls: [
          url(compact, '/v1/paid'),
          url(exact, '/v1/paid'),
          url(over, '/v1/paid'),
          url(chunked, '/v1/paid'),
          url(capped, '/v1/paid'),
          url(missing, '/v1/paid'),
        ],
      }, runtime, { allowLoopback: true });
      const row = (server) => runtime.dataset.find((item) => item.url === url(server, '/v1/paid'));
      const small = row(compact);
      assert.equal(small.score, 100);
      assert.equal(small.grade, 'A');
      assert.equal(small.checks.llmsTxt.pass, true);
      assert.equal(small.checks.llmsTxtOversized.pass, true);
      assert.equal(small.checks.llmsTxtOversized.earned, 0);
      assert.equal(small.checks.llmsTxtOversized.byteLength, 10585);
      assert.match(small.checks.llmsTxtOversized.detail, /10,585 bytes within the 100,000 byte budget/);
      assert.equal(small.repairUsd, null);
      assert.equal(small.repair.failures.some((failure) => failure.code === 'llms_txt_oversized'), false);

      const boundary = row(exact);
      assert.equal(boundary.score, 100);
      assert.equal(boundary.checks.llmsTxt.pass, true);
      assert.equal(boundary.checks.llmsTxt.detail, 'HTTP 200 text');
      assert.equal(boundary.checks.llmsTxtOversized.pass, true);
      assert.equal(boundary.checks.llmsTxtOversized.byteLength, 100000);
      assert.equal(boundary.repair.failures.some((failure) => failure.code === 'llms_txt_oversized'), false);

      const bloated = row(over);
      assert.equal(bloated.score, 85);
      assert.equal(bloated.grade, 'B');
      assert.equal(bloated.earnedPoints, 85);
      assert.equal(bloated.checks.llmsTxt.pass, true);
      assert.equal(bloated.checks.llmsTxtOversized.id, 'llms_txt_oversized');
      assert.equal(bloated.checks.llmsTxtOversized.pass, false);
      assert.equal(bloated.checks.llmsTxtOversized.earned, -15);
      assert.equal(bloated.checks.llmsTxtOversized.byteLength, 135734);
      assert.match(bloated.checks.llmsTxtOversized.detail, /context-bloat: 135,734 bytes > 100,000 byte budget/);
      assert.match(bloated.checks.llmsTxtOversized.detail, /Keep \/llms\.txt as a compact index under 100 KB and put verbose docs at \/llms-full\.txt/);
      assert.match(bloated.checks.llmsTxtOversized.detail, /first 80,000 characters/);
      assert.match(bloated.checks.llmsTxtOversized.detail, /https:\/\/samedaydesk\.com\/care\/buy\?offer=agent_front_door/);
      assert.equal(bloated.checks.llmsTxtOversized.detail.includes('\u2014'), false);
      assert.equal(bloated.repairUsd, 249);
      assert.equal(bloated.repairName, "One line for your customers' AI");
      assert.equal(bloated.repairOffer, 'agent_front_door');
      assert.equal(bloated.repairCheckoutUrl, 'https://samedaydesk.com/care/buy?offer=agent_front_door');
      assert.equal(bloated.repair.recommended.usd, 249);
      assert.equal(bloated.repair.failures[0].code, 'llms_txt_oversized');
      assert.match(bloated.fixSnippets.apply.join('\n'), /\/llms-full\.txt/);

      const streamed = row(chunked);
      assert.equal(streamed.checks.llmsTxtOversized.byteLength, 135734);
      assert.equal(streamed.checks.llmsTxtOversized.pass, false);
      assert.equal(streamed.score, 85);
      assert.equal(streamed.repairOffer, 'agent_front_door');

      const huge = row(capped);
      assert.equal(huge.checks.llmsTxtOversized.byteLength, declared);
      assert.equal(huge.checks.llmsTxtOversized.pass, false);
      assert.equal(huge.score, 85);
      assert.match(huge.checks.llmsTxtOversized.detail, /400,000 bytes > 100,000 byte budget/);
      assert.equal(huge.repairOffer, 'agent_front_door');

      const absent = row(missing);
      assert.equal(absent.score, 100);
      assert.equal(absent.checks.llmsTxt.pass, false);
      assert.equal(absent.checks.llmsTxt.detail, 'HTTP 404');
      assert.equal(absent.checks.llmsTxtOversized.pass, true);
      assert.equal(absent.checks.llmsTxtOversized.earned, 0);
      assert.equal(Object.hasOwn(absent.checks.llmsTxtOversized, 'byteLength'), false);
      assert.match(absent.checks.llmsTxtOversized.detail, /100,000 byte budget applies to HTTP 200/);
      assert.equal(absent.repair.failures.some((failure) => failure.code === 'llms_txt_oversized'), false);
      assert.equal(absent.repairUsd, null);

      assert.ok(runtime.charges.every((charge) => charge.eventName === 'host-audited'));
      assert.equal(runtime.charges.length, 6);
      assert.equal(runtime.totalChargedUsd(), 0.03);
    } finally {
      await Promise.all(servers.map((server) => new Promise((resolve) => server.close(resolve))));
    }
  });

  it('rejects an empty list and caps the batch at 200', async () => {
    const runtime = await localRuntime();
    await assert.rejects(() => run({ urls: ['   '] }, runtime), /Add at least one URL/);
    const capped = normalizeUrlList(Array.from({ length: 201 }, (_, index) => `https://example.com/${index}`), 200);
    assert.equal(capped.accepted.length, 200);
    assert.equal(capped.dropped, 1);
  });

  it('ships a valid Actor manifest and clean public copy', async () => {
    const actor = JSON.parse(await readFile(join(actorDir, '.actor/actor.json'), 'utf8'));
    const pricing = JSON.parse(await readFile(join(actorDir, '.actor/pay_per_event.json'), 'utf8'));
    const dataset = JSON.parse(await readFile(join(actorDir, '.actor/dataset_schema.json'), 'utf8'));
    assert.equal(actor.actorSpecification, 1);
    assert.equal(actor.name, 'mcp-x402-wire-auditor');
    assert.equal(actor.version, '0.1');
    assert.equal(actor.meta.generatedBy, 'Cursor with Grok 4.7');
    assert.deepEqual(Object.keys(pricing), ['host-audited']);
    for (const name of ['actor-start', 'apify-actor-start', 'apify-default-dataset-item', 'endpoint-audited']) {
      assert.equal(Object.hasOwn(pricing, name), false, name);
    }
    assert.equal(pricing['host-audited'].eventPriceUsd, 0.005);
    assert.equal(pricing['host-audited'].isPrimaryEvent, true);
    assert.equal(pricing['host-audited'].isOneTimeEvent, false);
    assert.match(pricing['host-audited'].eventDescription, /\$0\.005/);
    assert.match(pricing['host-audited'].eventDescription, /empty run/i);
    assert.equal(dataset.views.overview.display.component, 'table');
    assert.equal(dataset.fields.additionalProperties, false);
    assert.deepEqual(dataset.fields.required, OUTPUT_KEYS);
    const input = JSON.parse(await readFile(join(actorDir, '.actor/input_schema.json'), 'utf8'));
    assert.match(input.properties.urls.description, /https:\/\/example\.com/);
    assert.match(input.properties.urls.description, /200/);
    assert.match(input.properties.urls.description, /charges \$0/);
    assert.match(input.properties.urls.description, /does not succeed/);
    const source = await readFile(join(actorDir, 'src/audit.mjs'), 'utf8');
    assert.equal(source.includes('actor-start'), false);
    assert.equal(source.includes('apify-default-dataset-item'), false);
    assert.equal(source.includes('endpoint-audited'), false);
    const banned = ['\u2014', '\u2013', `OG${'-'}5`, `OG${'5'}`];
    const strayPrice = `${String.fromCharCode(36)}49`;
    for (const file of await walk(actorDir)) {
      const text = await readFile(file, 'utf8');
      for (const token of banned) assert.equal(text.includes(token), false, `${file} contains ${token}`);
      assert.equal(hasStrayPrice(text, strayPrice), false, `${file} contains ${strayPrice}`);
    }
    const readme = await readFile(join(actorDir, 'README.md'), 'utf8');
    assert.match(readme, /\$0\.005 per host/);
    assert.match(readme, /Empty run, no charge/);
    assert.equal(readme.includes('$0.01'), false);
    assert.match(readme, /https:\/\/samedaydesk\.com/);
    assert.match(readme, /https:\/\/neomorphic\.io\/lab\/wire-check/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/try\/read/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/credits\/pack-100/);
    assert.match(readme, /mcp\.apify\.com/);
    assert.equal(readme.startsWith('# '), false);
  });

  it('charges nothing and fails when every URL is invalid', async () => {
    const runtime = await localRuntime();
    await assert.rejects(
      () => run({
        urls: ['http://example.com/plain', 'https://192.168.1.9/x', 'not a url'],
      }, runtime),
      /Empty run is free/,
    );
    assert.equal(runtime.charges.length, 0);
    assert.equal(runtime.totalChargedUsd(), 0);
    assert.equal(runtime.dataset.length, 3);
    assert.equal(runtime.dataset.every((item) => item.charged === false), true);
  });

  it('charges $0 and fails when the cap cannot buy one host', async () => {
    const good = await listen(goodServer);
    const storage = await mkdtemp(join(tmpdir(), 'wire-auditor-cap-'));
    try {
      const base = `http://127.0.0.1:${good.address().port}`;
      const runtime = await localRuntime(0.004);
      await assert.rejects(
        () => run({ urls: [`${base}/v1/paid`] }, runtime, { allowLoopback: true }),
        /Empty run is free/,
      );
      assert.equal(runtime.charges.length, 0);
      assert.equal(runtime.totalChargedUsd(), 0);
      assert.equal(runtime.dataset.length, 0);
      const result = await runMain({ urls: [`${base}/v1/paid`] }, storage, {
        ACTOR_MAX_TOTAL_CHARGE_USD: '0.004',
      });
      assert.notEqual(result.code, 0);
      const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      assert.deepEqual(charges, []);
    } finally {
      await new Promise((resolve) => good.close(resolve));
      await rm(storage, { recursive: true, force: true });
    }
  });

  it('runs the entrypoint against the local server', async () => {
    const good = await listen(goodServer);
    const storage = await mkdtemp(join(tmpdir(), 'wire-auditor-'));
    try {
      const base = `http://127.0.0.1:${good.address().port}`;
      const result = await runMain({ urls: [`${base}/v1/paid`] }, storage);
      assert.equal(result.code, 0, result.stderr);
      const items = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
      assert.equal(items[0].score, 100);
      assert.equal(items[0].charged, true);
      assert.equal(items[0].wireCheckUrl, 'https://neomorphic.io/lab/wire-check');
      assert.match(items[0].badgeUrl, /^https:\/\/samedaydesk\.com\/api\/wire-repair\/badge\.svg\?url=/);
      const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      assert.deepEqual(charges.map((charge) => charge.eventName), ['host-audited']);
      assert.equal(charges[0].usd, 0.005);
    } finally {
      await new Promise((resolve) => good.close(resolve));
      await rm(storage, { recursive: true, force: true });
    }
  });
});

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

function hasStrayPrice(text, needle) {
  let from = 0;
  while (from < text.length) {
    const index = text.indexOf(needle, from);
    if (index < 0) return false;
    const before = index > 0 ? text[index - 1] : '';
    const after = text[index + needle.length] || '';
    if (!/\d/.test(before) && !/\d/.test(after)) return true;
    from = index + needle.length;
  }
  return false;
}

async function walk(dir, out = []) {
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    if (entry.name === 'node_modules' || entry.name === 'storage') continue;
    const path = join(dir, entry.name);
    if (entry.isDirectory()) await walk(path, out);
    else out.push(path);
  }
  return out;
}
