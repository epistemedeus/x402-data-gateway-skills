import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { resolveUrlList, run, TRIAL_URL } from '../src/audit.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');

function localRuntime() {
  return createRuntime({ forceLocal: true, ignoreEnvLimit: true });
}

function notFound() {
  return new Response('no', { status: 404, headers: { 'content-type': 'text/plain' } });
}

describe('wire auditor conversion', () => {
  it('accepts a singular url, falls back to the trial host, and drops an injected default', () => {
    assert.deepEqual(resolveUrlList({}).accepted, [TRIAL_URL]);
    assert.deepEqual(resolveUrlList(null).accepted, [TRIAL_URL]);
    assert.deepEqual(resolveUrlList({ url: ' https://example.com/v1 ' }).accepted, ['https://example.com/v1']);
    assert.deepEqual(resolveUrlList({ urls: 'https://example.com/only' }).accepted, ['https://example.com/only']);
    assert.deepEqual(resolveUrlList({ url: TRIAL_URL, urls: [TRIAL_URL] }).accepted, [TRIAL_URL]);
    assert.deepEqual(
      resolveUrlList({ url: 'https://example.com/v1', urls: [TRIAL_URL] }).accepted,
      ['https://example.com/v1'],
    );
    assert.deepEqual(
      resolveUrlList({ url: TRIAL_URL, urls: [TRIAL_URL, 'https://example.com/v1'] }).accepted,
      [TRIAL_URL, 'https://example.com/v1'],
    );
    assert.deepEqual(
      resolveUrlList({ url: 'https://b.example/one', urls: ['https://a.example/two'] }).accepted,
      ['https://a.example/two', 'https://b.example/one'],
    );
    assert.deepEqual(resolveUrlList({ urls: ['   '] }).accepted, []);
    assert.deepEqual(resolveUrlList({ url: '   ' }).accepted, []);
    const capped = resolveUrlList({
      urls: Array.from({ length: 201 }, (_, index) => `https://example.com/${index}`),
    });
    assert.equal(capped.accepted.length, 200);
    assert.equal(capped.dropped, 1);
  });

  it('bills one host for a singular url and nothing for a rejected url', async () => {
    const runtime = await localRuntime();
    const seen = [];
    await run({ url: 'https://example.com/v1' }, runtime, {
      fetchImpl: async (url) => {
        seen.push(String(url));
        return notFound();
      },
    });
    assert.ok(seen.length > 0);
    assert.ok(seen.every((url) => url.startsWith('https://example.com/')));
    assert.equal(runtime.dataset.length, 1);
    assert.equal(runtime.dataset[0].charged, true);
    assert.equal(runtime.charges.length, 1);
    assert.equal(runtime.charges[0].eventName, 'host-audited');
    assert.equal(runtime.charges[0].usd, 0.005);

    const empty = await localRuntime();
    await assert.rejects(() => run({ url: 'http://example.com/plain' }, empty), /Empty run is free/);
    assert.equal(empty.charges.length, 0);
    assert.equal(empty.totalChargedUsd(), 0);
    const blank = await localRuntime();
    await assert.rejects(() => run({ urls: ['   '] }, blank), /Add at least one URL/);
  });

  it('uses the trial host when the body omits url and urls', async () => {
    const runtime = await localRuntime();
    const seen = [];
    await run({}, runtime, {
      fetchImpl: async (url) => {
        seen.push(String(url));
        return notFound();
      },
    });
    assert.ok(seen.some((url) => url.startsWith(`${TRIAL_URL}/`) || url === TRIAL_URL));
    assert.ok(seen.every((url) => url.startsWith(TRIAL_URL)));
    assert.equal(runtime.charges.length, 1);
    assert.equal(runtime.charges[0].eventName, 'host-audited');
    assert.equal(runtime.totalChargedUsd(), 0.005);
  });

  it('keeps run memory at or under 512 MB and one zero-start event', async () => {
    const actor = JSON.parse(await readFile(join(actorDir, '.actor/actor.json'), 'utf8'));
    const input = JSON.parse(await readFile(join(actorDir, '.actor/input_schema.json'), 'utf8'));
    const pricing = JSON.parse(await readFile(join(actorDir, '.actor/pay_per_event.json'), 'utf8'));
    const readme = await readFile(join(actorDir, 'README.md'), 'utf8');
    assert.equal(actor.minMemoryMbytes, 128);
    assert.equal(actor.maxMemoryMbytes, 512);
    assert.ok(actor.minMemoryMbytes <= actor.maxMemoryMbytes);
    assert.equal(actor.defaultMemoryMbytes, '256');
    assert.equal(Number(actor.defaultMemoryMbytes), 256);
    assert.ok(Number(actor.defaultMemoryMbytes) <= 512);
    assert.equal(actor.defaultRunOptions.memoryMbytes, 256);
    assert.ok(actor.defaultRunOptions.memoryMbytes <= 512);
    assert.ok(actor.defaultRunOptions.memoryMbytes <= actor.maxMemoryMbytes);
    assert.ok(actor.description.length <= 200, String(actor.description.length));
    assert.match(actor.description, /\$0\.005/);
    assert.deepEqual(actor.categories, ['AI', 'DEVELOPER_TOOLS', 'MCP_SERVERS']);
    assert.equal(input.required, undefined);
    assert.equal(input.properties.url.type, 'string');
    assert.equal(input.properties.url.default, TRIAL_URL);
    assert.equal(input.properties.url.prefill, TRIAL_URL);
    assert.deepEqual(input.properties.urls.default, [TRIAL_URL]);
    assert.deepEqual(input.properties.urls.prefill, [TRIAL_URL]);
    assert.deepEqual(Object.keys(pricing), ['host-audited']);
    assert.equal(pricing['host-audited'].eventPriceUsd, 0.005);
    assert.equal(pricing['host-audited'].isPrimaryEvent, true);
    for (const name of ['actor-start', 'apify-actor-start', 'apify-default-dataset-item']) {
      assert.equal(Object.hasOwn(pricing, name), false, name);
    }
    const firstScreen = readme.split('\n## ')[0];
    assert.match(firstScreen, /https:\/\/mcp\.apify\.com\/\?tools=epistemedeus\/mcp-x402-wire-auditor/);
    assert.match(firstScreen, /replaces the default tool set/);
    assert.equal(firstScreen.includes('\u2014'), false);
    assert.equal(firstScreen.includes('\u2013'), false);
  });
});
