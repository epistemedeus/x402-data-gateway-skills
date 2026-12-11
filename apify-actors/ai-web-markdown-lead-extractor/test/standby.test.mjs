import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { resolveInputUrls, run } from '../src/extract.mjs';
import { resolveStandbyPort, startStandbyServer } from '../src/standby.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');

const PAGE_HTML = `<!doctype html>
<html>
<head><title>Acme Widgets</title></head>
<body>
<h1>Acme Widgets</h1>
<p>Email hello@acme.example for a demo. Plans start at $20 per seat.</p>
<a href="/contact">Contact</a>
<a href="https://twitter.com/acme">Twitter</a>
</body>
</html>`;

function listen(handler) {
  const server = createServer(handler);
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve(server));
  });
}

function close(server) {
  return new Promise((resolve) => server.close(resolve));
}

async function localRuntime() {
  return createRuntime({ forceLocal: true, ignoreEnvLimit: true });
}

async function withStandby(fn, { allowLoopback = true, fetchImpl } = {}) {
  const runtime = await localRuntime();
  const server = await startStandbyServer(runtime, { allowLoopback, fetchImpl, port: 0 });
  const port = server.address().port;
  try {
    await fn({ runtime, port, origin: `http://127.0.0.1:${port}` });
  } finally {
    await close(server);
  }
}

async function readJson(response) {
  const text = await response.text();
  return { status: response.status, type: response.headers.get('content-type'), text, body: JSON.parse(text) };
}

describe('standby HTTP and SE-12 input', () => {
  it('answers the readiness probe with HTTP 200 and zero charge', async () => {
    let fetches = 0;
    await withStandby(async ({ runtime, origin }) => {
      const probe = await fetch(`${origin}/?url=https://example.com`, {
        headers: { 'x-apify-container-server-readiness-probe': '1' },
        signal: AbortSignal.timeout(2000),
      });
      assert.equal(probe.status, 200);
      assert.match(probe.headers.get('content-type'), /text\/plain/);
      assert.equal((await probe.text()).trim(), 'ok');
      const ready = await readJson(await fetch(origin));
      assert.equal(ready.status, 200);
      assert.equal(ready.body.ready, true);
      assert.equal(ready.body.charged, false);
      assert.equal(runtime.charges.length, 0);
      assert.equal(runtime.totalChargedUsd(), 0);
      assert.equal(runtime.dataset.length, 0);
      assert.equal(fetches, 0);
    }, {
      fetchImpl: () => {
        fetches += 1;
        return new Promise(() => {});
      },
    });
  });

  it('extracts GET and POST url targets and bills one page each', async () => {
    const site = await listen((_req, res) => {
      res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
      res.end(PAGE_HTML);
    });
    try {
      const page = `http://127.0.0.1:${site.address().port}/home`;
      await withStandby(async ({ runtime, origin }) => {
        const got = await readJson(await fetch(`${origin}/?url=${encodeURIComponent(page)}`));
        assert.equal(got.status, 200);
        assert.equal(got.body.title, 'Acme Widgets');
        assert.match(got.body.markdown, /Acme Widgets/);
        assert.deepEqual(got.body.emails, ['hello@acme.example']);
        assert.equal(got.body.socialLinks[0].network, 'x');
        assert.equal(got.body.charged, true);
        assert.equal(got.body.error, null);
        assert.deepEqual(runtime.charges.map((charge) => charge.eventName), ['page-extracted']);
        assert.equal(runtime.totalChargedUsd(), 0.0015);

        const posted = await readJson(await fetch(origin, {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ url: page }),
        }));
        assert.equal(posted.status, 200);
        assert.equal(posted.body.title, 'Acme Widgets');
        assert.match(posted.body.markdown, /hello@acme\.example/);
        assert.deepEqual(posted.body.emails, ['hello@acme.example']);
        assert.equal(posted.body.charged, true);
        assert.equal(runtime.charges.length, 2);
        assert.equal(runtime.totalChargedUsd(), 0.003);
        assert.equal(runtime.charges.every((charge) => charge.eventName === 'page-extracted'), true);

        const listed = await readJson(await fetch(origin, {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ urls: [page] }),
        }));
        assert.equal(listed.status, 200);
        assert.equal(listed.body.charged, true);
        assert.equal(runtime.charges.length, 3);

        const markdown = await fetch(`${origin}/?url=${encodeURIComponent(page)}`, {
          headers: { accept: 'text/markdown' },
        });
        assert.equal(markdown.status, 200);
        assert.match(markdown.headers.get('content-type'), /text\/markdown/);
        assert.match(await markdown.text(), /# Acme Widgets/);
        assert.equal(runtime.charges.length, 4);
        assert.equal(runtime.totalChargedUsd(), 0.006);
      });
    } finally {
      await close(site);
    }
  });

  it('rejects private and loopback targets with HTTP 400 and zero charge', async () => {
    await withStandby(async ({ runtime, origin }) => {
      const targets = [
        'https://10.1.1.1/latest/meta-data',
        'https://169.254.169.254/latest/meta-data',
        'https://192.168.1.20/admin',
        'http://127.0.0.1/secret',
      ];
      for (const target of targets) {
        const got = await readJson(await fetch(`${origin}/?url=${encodeURIComponent(target)}`));
        assert.equal(got.status, 400, target);
        assert.equal(got.body.charged, false);
        assert.equal(['private_host', 'loopback_blocked'].includes(got.body.error), true, got.body.error);
      }
      const posted = await readJson(await fetch(origin, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ url: 'https://172.16.0.4/internal' }),
      }));
      assert.equal(posted.status, 400);
      assert.equal(posted.body.error, 'private_host');
      assert.equal(posted.body.charged, false);
      const empty = await readJson(await fetch(origin, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({}),
      }));
      assert.equal(empty.status, 400);
      assert.equal(empty.body.error, 'url_required');
      assert.equal(runtime.charges.length, 0);
      assert.equal(runtime.totalChargedUsd(), 0);
      assert.equal(runtime.dataset.every((item) => item.charged === false), true);
    }, {
      allowLoopback: false,
      fetchImpl: () => {
        throw new Error('standby fetched a rejected URL');
      },
    });
  });

  it('does not bill a standby fetch that fails', async () => {
    const site = await listen((_req, res) => {
      res.writeHead(404, { 'content-type': 'text/plain' });
      res.end('missing');
    });
    try {
      const page = `http://127.0.0.1:${site.address().port}/missing`;
      await withStandby(async ({ runtime, origin }) => {
        const got = await readJson(await fetch(`${origin}/?url=${encodeURIComponent(page)}`));
        assert.equal(got.status, 422);
        assert.equal(got.body.charged, false);
        assert.equal(got.body.items[0].charged, false);
        assert.equal(got.body.items[0].status, 404);
        assert.equal(runtime.charges.length, 0);
        assert.equal(runtime.totalChargedUsd(), 0);
      });
    } finally {
      await close(site);
    }
  });

  it('accepts a singular url and defaults an empty standard run to example.com', async () => {
    assert.deepEqual(resolveInputUrls(undefined).accepted, ['https://example.com']);
    assert.deepEqual(resolveInputUrls({}).accepted, ['https://example.com']);
    assert.deepEqual(resolveInputUrls({ url: ' https://acme.example/docs ' }).accepted, ['https://acme.example/docs']);
    assert.deepEqual(
      resolveInputUrls({ url: 'https://acme.example', urls: ['https://example.com'] }).accepted,
      ['https://acme.example'],
    );
    assert.deepEqual(
      resolveInputUrls({ url: 'https://example.com', urls: ['https://acme.example', 'https://other.example'] }).accepted,
      ['https://acme.example', 'https://other.example'],
    );
    assert.deepEqual(resolveInputUrls({ urls: [] }).accepted, []);

    const site = await listen((_req, res) => {
      res.writeHead(200, { 'content-type': 'text/html' });
      res.end('<title>Singular</title><p>Email one@acme.example</p>');
    });
    try {
      const page = `http://127.0.0.1:${site.address().port}/one`;
      const runtime = await localRuntime();
      await run({
        url: page,
        urls: ['https://example.com'],
      }, runtime, {
        allowLoopback: true,
        fetchImpl: (target, init) => {
          const host = new URL(target).hostname;
          if (host !== '127.0.0.1') throw new Error(`fetched ${host}`);
          return globalThis.fetch(target, init);
        },
      });
      assert.equal(runtime.dataset.length, 1);
      assert.equal(runtime.dataset[0].title, 'Singular');
      assert.deepEqual(runtime.dataset[0].emails, ['one@acme.example']);
      assert.deepEqual(runtime.charges.map((charge) => charge.eventName), ['page-extracted']);
      assert.equal(runtime.totalChargedUsd(), 0.0015);

      const batch = await localRuntime();
      await run({
        url: 'https://example.com',
        urls: [page],
      }, batch, {
        allowLoopback: true,
        fetchImpl: (target, init) => {
          const host = new URL(target).hostname;
          if (host !== '127.0.0.1') throw new Error(`fetched ${host}`);
          return globalThis.fetch(target, init);
        },
      });
      assert.equal(batch.dataset.length, 1);
      assert.ok(batch.dataset[0].url.endsWith('/one'));
      assert.equal(batch.totalChargedUsd(), 0.0015);

      const fallback = await localRuntime();
      const seen = [];
      await run({}, fallback, {
        fetchImpl: async (target) => {
          seen.push(String(target));
          const url = new URL(target);
          if (url.pathname !== '/') return new Response('no', { status: 404 });
          return new Response('<title>Example Domain</title><p>Email hello@example.com</p>', {
            status: 200,
            headers: { 'content-type': 'text/html' },
          });
        },
      });
      assert.ok(seen.some((target) => target.startsWith('https://example.com')));
      assert.equal(fallback.dataset[0].title, 'Example Domain');
      assert.deepEqual(fallback.dataset[0].emails, ['hello@example.com']);
      assert.equal(fallback.dataset[0].charged, true);
      assert.deepEqual(fallback.charges.map((charge) => charge.eventName), ['page-extracted']);
      assert.equal(fallback.totalChargedUsd(), 0.0015);

      const storage = await mkdtemp(join(tmpdir(), 'lead-extractor-url-'));
      try {
        const result = await runMain({ url: page }, storage);
        assert.equal(result.code, 0, result.stderr);
        const items = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
        const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
        assert.equal(items.length, 1);
        assert.equal(items[0].title, 'Singular');
        assert.equal(items[0].charged, true);
        assert.deepEqual(charges.map((charge) => charge.eventName), ['page-extracted']);
        assert.equal(charges[0].usd, 0.0015);
      } finally {
        await rm(storage, { recursive: true, force: true });
      }
    } finally {
      await close(site);
    }
  });

  it('keeps memory at or below 512 MB and bills only page-extracted', async () => {
    const actor = JSON.parse(await readFile(join(actorDir, '.actor/actor.json'), 'utf8'));
    const pricing = JSON.parse(await readFile(join(actorDir, '.actor/pay_per_event.json'), 'utf8'));
    assert.equal(actor.minMemoryMbytes, 128);
    assert.equal(actor.maxMemoryMbytes, 512);
    assert.equal(actor.defaultMemoryMbytes, 256);
    assert.equal(actor.defaultRunOptions.memoryMbytes, 256);
    for (const value of [
      actor.minMemoryMbytes,
      actor.maxMemoryMbytes,
      actor.defaultMemoryMbytes,
      actor.defaultRunOptions.memoryMbytes,
    ]) {
      assert.ok(value <= 512, String(value));
    }
    assert.ok(actor.minMemoryMbytes <= actor.defaultRunOptions.memoryMbytes);
    assert.ok(actor.defaultRunOptions.memoryMbytes <= actor.maxMemoryMbytes);
    assert.equal(actor.usesStandbyMode, true);
    assert.deepEqual(actor.categories, ['AI', 'AUTOMATION', 'DEVELOPER_TOOLS', 'MCP_SERVERS']);
    assert.equal(actor.title, 'URL to Markdown & Lead Extractor MCP Server');
    assert.equal(actor.title.startsWith('URL to Markdown'), true);
    assert.match(actor.title, /MCP Server/);
    assert.ok(actor.title.length <= 50, String(actor.title.length));
    assert.ok(actor.description.length > 0);
    assert.ok(actor.description.length < 200, String(actor.description.length));
    assert.equal(actor.description.includes('\u2014'), false);
    assert.match(actor.description, /MCP server/);
    assert.match(actor.description, /\$0\.0015 for a saved HTTP 200 page, \$0 when nothing is saved, no start event/);
    assert.match(actor.description, /https:\/\/epistemedeus--ai-web-markdown-lead-extractor\.apify\.actor/);
    assert.equal(JSON.parse(actor.exampleRunInput.body).url, 'https://example.com');
    assert.deepEqual(Object.keys(pricing), ['page-extracted']);
    assert.equal(pricing['page-extracted'].eventPriceUsd, 0.0015);
    assert.equal(pricing['page-extracted'].isPrimaryEvent, true);
    for (const name of ['actor-start', 'apify-actor-start', 'apify-default-dataset-item']) {
      assert.equal(Object.hasOwn(pricing, name), false, name);
    }
    const source = [
      await readFile(join(actorDir, 'src/extract.mjs'), 'utf8'),
      await readFile(join(actorDir, 'src/standby.mjs'), 'utf8'),
      await readFile(join(actorDir, 'src/main.mjs'), 'utf8'),
    ].join('\n');
    assert.equal(source.includes('actor-start'), false);
    assert.equal(source.includes('apify-default-dataset-item'), false);
    assert.equal(resolveStandbyPort({}), 4321);
    assert.equal(resolveStandbyPort({ ACTOR_WEB_SERVER_PORT: '4400', APIFY_CONTAINER_PORT: '4500' }), 4400);
    assert.equal(resolveStandbyPort({ APIFY_CONTAINER_PORT: '4500' }), 4500);
  });

  it('serves the readiness probe from the standby entrypoint', async () => {
    const child = spawn(process.execPath, ['src/main.mjs'], {
      cwd: actorDir,
      env: {
        ...process.env,
        APIFY_IS_AT_HOME: '',
        APIFY_META_ORIGIN: 'STANDBY',
        ACTOR_ALLOW_LOOPBACK: '1',
        ACTOR_WEB_SERVER_PORT: '0',
        APIFY_CONTAINER_PORT: '',
        ACTOR_INPUT_JSON: '',
        ACTOR_MAX_TOTAL_CHARGE_USD: '',
      },
    });
    let stdout = '';
    let stderr = '';
    try {
      const port = await new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error(`standby did not listen\n${stdout}\n${stderr}`)), 8000);
        const finish = (value) => {
          clearTimeout(timer);
          resolve(value);
        };
        child.stdout.on('data', (chunk) => {
          stdout += chunk;
          const match = stdout.match(/Standby HTTP listening on (\d+)/);
          if (match) finish(Number(match[1]));
        });
        child.stderr.on('data', (chunk) => {
          stderr += chunk;
        });
        child.on('exit', (code) => {
          clearTimeout(timer);
          reject(new Error(`standby exited ${code}\n${stdout}\n${stderr}`));
        });
      });
      const response = await fetch(`http://127.0.0.1:${port}/`, {
        headers: { 'x-apify-container-server-readiness-probe': '1' },
        signal: AbortSignal.timeout(2000),
      });
      assert.equal(response.status, 200);
      assert.equal((await response.text()).trim(), 'ok');
    } finally {
      child.kill('SIGTERM');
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
        APIFY_META_ORIGIN: '',
        ACTOR_ALLOW_LOOPBACK: '1',
        ACTOR_INPUT_JSON: JSON.stringify(input),
        ACTOR_LOCAL_STORAGE_DIR: storageDir,
        ACTOR_MAX_TOTAL_CHARGE_USD: '',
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
