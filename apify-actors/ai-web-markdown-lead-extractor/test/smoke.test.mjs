import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { normalizeUrlList, run } from '../src/extract.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');

const HOME_HTML = `<!doctype html>
<html>
<head>
<title>Acme Widgets</title>
<meta name="description" content="Acme sells widgets to teams.">
<link rel="canonical" href="/home">
<meta name="generator" content="WordPress 6.5">
<script type="application/ld+json">{"@type":"Product","name":"Widget","offers":{"@type":"Offer","price":"20","priceCurrency":"USD"}}</script>
</head>
<body>
<h1>Acme Widgets</h1>
<p>Email hello@acme.example for a demo. Plans start at $20 per seat.</p>
<a href="https://twitter.com/acme">Twitter</a>
<a href="/contact">Contact</a>
<a href="/pricing">Pricing</a>
<a href="/llms.txt">LLMs</a>
<script src="https://js.stripe.com/v3/"></script>
</body>
</html>`;

function listen(handler) {
  const server = createServer(handler);
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve(server));
  });
}

async function localRuntime(maxChargeUsd) {
  return createRuntime({
    forceLocal: true,
    ignoreEnvLimit: maxChargeUsd == null,
    maxChargeUsd,
  });
}

describe('ai web markdown lead extractor', () => {
  it('extracts a page, follows a safe redirect, and bills one saved page', async () => {
    const server = await listen((req, res) => {
      const path = new URL(req.url, 'http://127.0.0.1').pathname;
      if (path === '/go') {
        res.writeHead(302, { location: '/home' });
        res.end();
        return;
      }
      if (path === '/steal') {
        res.writeHead(302, { location: 'http://169.254.169.254/latest' });
        res.end();
        return;
      }
      if (path === '/missing') {
        res.writeHead(404, { 'content-type': 'text/plain' });
        res.end('missing');
        return;
      }
      if (path === '/llms.txt') {
        res.writeHead(200, { 'content-type': 'text/plain' });
        res.end('# Acme');
        return;
      }
      if (path === '/mcp') {
        res.writeHead(200, { 'content-type': 'application/json' });
        res.end('{}');
        return;
      }
      if (path === '/home') {
        res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', server: 'cloudflare', 'x-powered-by': 'PHP/8.3' });
        res.end(HOME_HTML);
        return;
      }
      res.writeHead(404, { 'content-type': 'text/plain' });
      res.end('missing');
    });
    try {
      const base = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime();
      await run({
        urls: [
          `${base}/go`,
          `${base}/go`,
          `${base}/missing`,
          `${base}/steal`,
          'http://example.com/not-secure',
          'https://user:pass@example.com/secret',
          'https://10.1.1.1/internal',
        ],
        maxConcurrency: 2,
      }, runtime, { allowLoopback: true });
      const charged = runtime.dataset.filter((item) => item.charged);
      assert.equal(charged.length, 1);
      assert.deepEqual(runtime.charges.map((charge) => charge.eventName), [
        'page-extracted',
      ]);
      assert.equal(runtime.totalChargedUsd(), 0.0015);
      assert.equal(runtime.charges.some((charge) => charge.eventName !== 'page-extracted'), false);
      const schema = JSON.parse(await readFile(join(actorDir, '.actor/dataset_schema.json'), 'utf8'));
      const allowed = Object.keys(schema.fields.properties).sort();
      for (const item of runtime.dataset) {
        assert.deepEqual(Object.keys(item).sort(), allowed);
        assert.equal(schema.fields.required.includes('charged'), true);
      }
      const home = runtime.dataset.find((item) => item.url.endsWith('/go'));
      assert.equal(home.status, 200);
      assert.equal(home.title, 'Acme Widgets');
      assert.equal(home.metaDescription, 'Acme sells widgets to teams.');
      assert.ok(home.finalUrl.endsWith('/home'));
      assert.ok(home.canonicalUrl.endsWith('/home'));
      assert.match(home.markdown, /# Acme Widgets/);
      assert.ok(home.wordCount > 5);
      assert.equal(home.jsonLd[0]['@type'], 'Product');
      assert.deepEqual(home.emails, ['hello@acme.example']);
      assert.equal(home.socialLinks[0].network, 'x');
      assert.ok(home.contactLinks.some((link) => link.url.endsWith('/contact')));
      assert.ok(home.pricingSignals.pricingLinks.some((link) => link.url.endsWith('/pricing')));
      assert.ok(home.pricingSignals.currencyExamples.includes('$20'));
      assert.equal(home.pricingSignals.schemaOffers[0].price, '20');
      assert.ok(home.techSignals.detected.includes('stripe'));
      assert.ok(home.techSignals.detected.includes('wordpress'));
      assert.equal(home.techSignals.server, 'cloudflare');
      assert.equal(home.agentReadiness.llmsTxt.linked, true);
      assert.equal(home.agentReadiness.llmsTxt.status, 200);
      assert.equal(home.agentReadiness.mcp.status, 200);
      assert.equal(home.agentReadiness.aiCatalog.status, 404);
      const missing = runtime.dataset.find((item) => item.url.endsWith('/missing'));
      assert.equal(missing.status, 404);
      assert.equal(missing.error, null);
      assert.equal(missing.charged, false);
      const stolen = runtime.dataset.find((item) => item.url.endsWith('/steal'));
      assert.equal(stolen.error, 'private_host');
      assert.equal(stolen.charged, false);
      assert.equal(runtime.dataset.find((item) => item.url.startsWith('http://example.com')).error, 'https_required');
      assert.equal(runtime.dataset.find((item) => item.url.includes('user:pass')).error, 'credentials_in_url');
      assert.equal(runtime.dataset.find((item) => item.url.includes('10.1.1.1')).error, 'private_host');
      assert.equal(runtime.dataset.filter((item) => item.error && !item.charged).length, 4);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('stops before the next page when the spending cap is one page', async () => {
    const server = await listen((_req, res) => {
      res.writeHead(200, { 'content-type': 'text/html' });
      res.end('<title>One</title><p>Hello budget.</p>');
    });
    try {
      const base = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime(0.0015);
      await run({
        urls: [`${base}/a`, `${base}/b`, `${base}/c`],
        extractContacts: false,
        extractPricing: false,
        extractTechSignals: false,
      }, runtime, { allowLoopback: true });
      assert.equal(runtime.dataset.length, 1);
      assert.equal(runtime.dataset[0].charged, true);
      assert.equal(runtime.totalChargedUsd(), 0.0015);
      assert.deepEqual(runtime.charges.map((charge) => charge.eventName), ['page-extracted']);
      assert.equal(runtime.dataset[0].emails.length, 0);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('does not bill a repeated page key twice and rejects an empty list', async () => {
    const runtime = await localRuntime();
    const first = await runtime.charge({ eventName: 'page-extracted', idempotencyKey: 'page:https://example.com' });
    const second = await runtime.charge({ eventName: 'page-extracted', idempotencyKey: 'page:https://example.com' });
    assert.equal(first.chargedCount, 1);
    assert.equal(second.chargedCount, 0);
    assert.equal(second.duplicate, true);
    assert.equal(runtime.totalChargedUsd(), 0.0015);
    await assert.rejects(() => run({ urls: [] }, runtime), /Add at least one URL/);
    const capped = normalizeUrlList(Array.from({ length: 501 }, (_, index) => `https://example.com/${index}`));
    assert.equal(capped.accepted.length, 500);
    assert.equal(capped.dropped, 1);
  });

  it('ships a valid Actor manifest and clean public copy', async () => {
    const actor = JSON.parse(await readFile(join(actorDir, '.actor/actor.json'), 'utf8'));
    const input = JSON.parse(await readFile(join(actorDir, '.actor/input_schema.json'), 'utf8'));
    const output = JSON.parse(await readFile(join(actorDir, '.actor/output_schema.json'), 'utf8'));
    const dataset = JSON.parse(await readFile(join(actorDir, '.actor/dataset_schema.json'), 'utf8'));
    const pricing = JSON.parse(await readFile(join(actorDir, '.actor/pay_per_event.json'), 'utf8'));
    assert.equal(actor.actorSpecification, 1);
    assert.equal(actor.name, 'ai-web-markdown-lead-extractor');
    assert.equal(actor.version, '0.1');
    assert.equal(actor.meta.generatedBy, 'Cursor with Grok 4.7');
    assert.equal(actor.dockerfile, '../Dockerfile');
    assert.equal(actor.usesStandbyMode, true);
    assert.equal(actor.title, 'URL to Markdown & Lead Extractor MCP Server');
    assert.equal(actor.title.startsWith('URL to Markdown'), true);
    assert.match(actor.title, /MCP Server/);
    assert.ok(actor.title.length >= 40 && actor.title.length <= 50, String(actor.title.length));
    assert.ok(actor.description.length > 0 && actor.description.length < 200, String(actor.description.length));
    assert.equal(actor.description.includes('\u2014'), false);
    assert.match(actor.description, /MCP server/);
    assert.match(actor.description, /\$0\.0015 for a saved HTTP 200 page/);
    assert.match(actor.description, /\$0 when nothing is saved/);
    assert.match(actor.description, /no start event/);
    assert.match(actor.description, /https:\/\/epistemedeus--ai-web-markdown-lead-extractor\.apify\.actor/);
    assert.equal(actor.minMemoryMbytes, 128);
    assert.equal(actor.maxMemoryMbytes, 512);
    assert.equal(actor.defaultMemoryMbytes, 256);
    assert.equal(actor.defaultRunOptions.memoryMbytes, 256);
    assert.ok(actor.defaultRunOptions.memoryMbytes <= actor.maxMemoryMbytes);
    assert.deepEqual(actor.categories, ['AI', 'AUTOMATION', 'DEVELOPER_TOOLS', 'MCP_SERVERS']);
    assert.equal(JSON.parse(actor.exampleRunInput.body).url, 'https://example.com');
    assert.equal(input.schemaVersion, 1);
    assert.deepEqual(input.required, []);
    assert.equal(input.properties.url.type, 'string');
    assert.equal(input.properties.url.prefill, 'https://example.com');
    assert.equal(input.properties.url.default, 'https://example.com');
    assert.deepEqual(input.properties.urls.default, ['https://example.com']);
    assert.equal(input.properties.extractContacts.default, true);
    assert.equal(output.actorOutputSchemaVersion, 1);
    assert.equal(dataset.actorSpecification, 1);
    assert.equal(dataset.views.overview.display.component, 'table');
    assert.deepEqual(Object.keys(pricing), ['page-extracted']);
    for (const name of ['actor-start', 'apify-actor-start', 'apify-default-dataset-item']) {
      assert.equal(Object.hasOwn(pricing, name), false, name);
    }
    assert.equal(pricing['page-extracted'].eventPriceUsd, 0.0015);
    assert.equal(pricing['page-extracted'].isPrimaryEvent, true);
    assert.equal(pricing['page-extracted'].isOneTimeEvent, false);
    assert.match(pricing['page-extracted'].eventDescription, /\$0\.0015/);
    assert.match(pricing['page-extracted'].eventDescription, /free plan/i);
    assert.match(pricing['page-extracted'].eventDescription, /empty run/i);
    assert.match(input.properties.urls.description, /https:\/\/example\.com/);
    assert.match(input.properties.urls.description, /500/);
    assert.match(input.properties.urls.description, /charges \$0/);
    assert.match(input.properties.urls.description, /does not succeed/);
    assert.equal(input.properties.urls.prefill[0], 'https://example.com');
    assert.equal(input.properties.urls.maxItems, 500);
    const source = await readFile(join(actorDir, 'src/extract.mjs'), 'utf8');
    assert.equal(source.includes('actor-start'), false);
    assert.equal(source.includes('apify-default-dataset-item'), false);
    assert.equal(dataset.fields.additionalProperties, false);
    assert.deepEqual(dataset.fields.required, Object.keys(dataset.fields.properties));
    const files = await walk(actorDir);
    const banned = ['\u2014', '\u2013', `${String.fromCharCode(36)}49`, `OG${'-'}5`, `OG${'5'}`];
    for (const file of files) {
      const text = await readFile(file, 'utf8');
      for (const token of banned) assert.equal(text.includes(token), false, `${file} contains ${token}`);
    }
    const readme = await readFile(join(actorDir, 'README.md'), 'utf8');
    assert.match(readme, /Empty run, no charge/);
    assert.match(readme, /\$0\.0015 per valid saved page/);
    assert.equal(readme.includes('$0.002'), false);
    assert.equal(readme.includes('$0.005'), false);
    assert.match(readme, /No Apify account\? Call directly via x402 or \$5 prepaid pack/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/try\/read/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/read(?!\/)/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/credits\/pack-100/);
    assert.match(readme, /https:\/\/samedaydesk\.com/);
    assert.match(readme, /https:\/\/neomorphic\.io/);
    assert.match(readme, /mcp\.apify\.com/);
    assert.match(readme.slice(0, 700), /https:\/\/mcp\.apify\.com\/\?tools=epistemedeus\/ai-web-markdown-lead-extractor/);
    assert.match(readme.slice(0, 700), /replaces the default/);
    assert.match(readme.slice(0, 700), /1-click connect/);
    assert.match(readme.slice(0, 700), /Live Standby HTTP: https:\/\/epistemedeus--ai-web-markdown-lead-extractor\.apify\.actor/);
    assert.match(readme, /https:\/\/agents\.samedaydesk\.com\/md\//);
    assert.equal(readme.startsWith('# '), false);
  });

  it('charges nothing and fails when every URL is invalid, blocked, or unsuccessful', async () => {
    const server = await listen((_req, res) => {
      res.writeHead(403, { 'content-type': 'text/plain' });
      res.end('blocked');
    });
    try {
      const base = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime();
      await assert.rejects(
        () => run({
          urls: [
            `${base}/blocked`,
            'https://10.1.1.1/internal',
            'http://example.com/plain',
            'not a url',
          ],
        }, runtime, { allowLoopback: true }),
        /Empty run is free/,
      );
      assert.equal(runtime.charges.length, 0);
      assert.equal(runtime.totalChargedUsd(), 0);
      assert.equal(runtime.dataset.length, 4);
      assert.equal(runtime.dataset.every((item) => item.charged === false), true);
      assert.equal(runtime.dataset.find((item) => item.url.endsWith('/blocked')).status, 403);
      const schema = JSON.parse(await readFile(join(actorDir, '.actor/dataset_schema.json'), 'utf8'));
      const allowed = Object.keys(schema.fields.properties).sort();
      for (const item of runtime.dataset) {
        assert.deepEqual(Object.keys(item).sort(), allowed);
        for (const key of schema.fields.required) assert.equal(Object.hasOwn(item, key), true);
      }
      const storage = await mkdtemp(join(tmpdir(), 'lead-extractor-empty-'));
      try {
        const result = await runMain({
          urls: ['https://192.168.0.8/secret', 'http://example.com/plain'],
        }, storage);
        assert.notEqual(result.code, 0);
        const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
        const items = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
        assert.deepEqual(charges, []);
        assert.equal(items.length, 2);
        assert.equal(items.every((item) => item.charged === false), true);
      } finally {
        await rm(storage, { recursive: true, force: true });
      }
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('charges $0 and fails when the cap cannot buy one page', async () => {
    const server = await listen((_req, res) => {
      res.writeHead(200, { 'content-type': 'text/html' });
      res.end('<title>Too small</title><p>Hello cap.</p>');
    });
    const storage = await mkdtemp(join(tmpdir(), 'lead-extractor-cap-'));
    try {
      const base = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime(0.001);
      await assert.rejects(
        () => run({ urls: [`${base}/page`] }, runtime, { allowLoopback: true }),
        /Empty run is free/,
      );
      assert.equal(runtime.charges.length, 0);
      assert.equal(runtime.totalChargedUsd(), 0);
      assert.equal(runtime.dataset.length, 0);
      const result = await runMain({ urls: [`${base}/page`] }, storage, {
        ACTOR_MAX_TOTAL_CHARGE_USD: '0.001',
      });
      assert.notEqual(result.code, 0);
      const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      assert.deepEqual(charges, []);
    } finally {
      await new Promise((resolve) => server.close(resolve));
      await rm(storage, { recursive: true, force: true });
    }
  });

  it('runs the entrypoint against the local server and writes the dataset', async () => {
    const server = await listen((_req, res) => {
      res.writeHead(200, { 'content-type': 'text/html' });
      res.end('<title>Spawned</title><p>Hello from the entrypoint.</p>');
    });
    const storage = await mkdtemp(join(tmpdir(), 'lead-extractor-'));
    try {
      const base = `http://127.0.0.1:${server.address().port}`;
      const result = await runMain({ urls: [`${base}/page`], extractContacts: false }, storage);
      assert.equal(result.code, 0, result.stderr);
      const items = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
      assert.equal(items.length, 1);
      assert.equal(items[0].title, 'Spawned');
      assert.equal(items[0].charged, true);
      const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      assert.deepEqual(charges.map((charge) => charge.eventName), ['page-extracted']);
      assert.equal(charges[0].usd, 0.0015);
    } finally {
      await new Promise((resolve) => server.close(resolve));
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
        APIFY_META_ORIGIN: '',
        ACTOR_ALLOW_LOOPBACK: '1',
        ACTOR_INPUT_JSON: JSON.stringify(input),
        ACTOR_LOCAL_STORAGE_DIR: storageDir,
        ACTOR_MAX_TOTAL_CHARGE_USD: '',
        ...extraEnv,
      },
    });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => {
      stdout += chunk;
    });
    child.stderr.on('data', (chunk) => {
      stderr += chunk;
    });
    child.on('exit', (code) => resolve({ code, stdout, stderr }));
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
