import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { normalizeUrlList, run } from '../src/audit.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const PAYMENT = '{"accepts":["exact"]}';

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
      'payment-required': PAYMENT,
      'access-control-expose-headers': 'PAYMENT-REQUIRED, PAYMENT-RESPONSE',
    });
    return;
  }
  send(res, 404, '{"error":"missing"}');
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
      assert.equal(clean.checks.x402.paymentRequiredLineBytes, Buffer.byteLength(`PAYMENT-REQUIRED: ${PAYMENT}\r\n`));
      assert.equal(clean.blockerCount, 0);
      assert.match(clean.fixSnippets.express, /Access-Control-Expose-Headers/);
      assert.equal(clean.fixSnippets.repairUrl, 'https://samedaydesk.com');
      assert.equal(clean.fixSnippets.labUrl, 'https://neomorphic.io');
      assert.equal(JSON.stringify(clean).includes(PAYMENT), false);

      const broken = runtime.dataset.find((item) => item.url === `${badBase}/paid`);
      assert.equal(broken.score, 55);
      assert.equal(broken.grade, 'D');
      assert.equal(broken.checks.x402.corsExposesPaymentHeaders, false);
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

      assert.equal(runtime.dataset.find((item) => item.url.startsWith('http://example.com')).error, 'https_required');
      assert.equal(runtime.dataset.find((item) => item.url.includes('192.168.1.9')).charged, false);
      assert.equal(runtime.charges.filter((charge) => charge.eventName === 'endpoint-audited').length, 3);
      assert.equal(runtime.totalChargedUsd(), 0.04);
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

      const capped = await localRuntime(0.02);
      await run({ urls: [`${base}/v1/paid`, `${base}/v1/other`] }, capped, { allowLoopback: true });
      assert.equal(capped.dataset.length, 1);
      assert.equal(capped.totalChargedUsd(), 0.02);
    } finally {
      await new Promise((resolve) => good.close(resolve));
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
    assert.equal(pricing['actor-start'].eventPriceUsd, 0.01);
    assert.equal(pricing['actor-start'].isOneTimeEvent, true);
    assert.equal(pricing['endpoint-audited'].eventPriceUsd, 0.01);
    assert.equal(pricing['endpoint-audited'].isPrimaryEvent, true);
    assert.equal(dataset.views.overview.display.component, 'table');
    const banned = ['\u2014', '\u2013', `${String.fromCharCode(36)}49`, `OG${'-'}5`, `OG${'5'}`];
    for (const file of await walk(actorDir)) {
      const text = await readFile(file, 'utf8');
      for (const token of banned) assert.equal(text.includes(token), false, `${file} contains ${token}`);
    }
    const readme = await readFile(join(actorDir, 'README.md'), 'utf8');
    assert.match(readme, /https:\/\/samedaydesk\.com/);
    assert.match(readme, /https:\/\/neomorphic\.io/);
    assert.match(readme, /mcp\.apify\.com/);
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
    } finally {
      await new Promise((resolve) => good.close(resolve));
      await rm(storage, { recursive: true, force: true });
    }
  });
});

function runMain(input, storageDir) {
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
    if (entry.name === 'node_modules' || entry.name === 'storage') continue;
    const path = join(dir, entry.name);
    if (entry.isDirectory()) await walk(path, out);
    else out.push(path);
  }
  return out;
}
