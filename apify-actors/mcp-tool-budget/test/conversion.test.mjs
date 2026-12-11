import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { resolveUrlList, run, TRIAL_URL } from '../src/budget.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');

function localRuntime() {
  return createRuntime({ forceLocal: true, ignoreEnvLimit: true });
}

describe('tool budget conversion', () => {
  it('accepts a singular url, falls back to the compact server, and drops an injected default', () => {
    assert.deepEqual(resolveUrlList({}).accepted, [TRIAL_URL]);
    assert.deepEqual(resolveUrlList(null).accepted, [TRIAL_URL]);
    assert.equal(TRIAL_URL, 'https://agents.samedaydesk.com/mcp/compact');
    assert.deepEqual(resolveUrlList({ url: ' https://example.com/mcp ' }).accepted, ['https://example.com/mcp']);
    assert.deepEqual(resolveUrlList({ urls: 'https://example.com/mcp' }).accepted, ['https://example.com/mcp']);
    assert.deepEqual(resolveUrlList({ url: TRIAL_URL, urls: [TRIAL_URL] }).accepted, [TRIAL_URL]);
    assert.deepEqual(
      resolveUrlList({ url: 'https://example.com/mcp', urls: [TRIAL_URL] }).accepted,
      ['https://example.com/mcp'],
    );
    assert.deepEqual(
      resolveUrlList({ url: TRIAL_URL, urls: [TRIAL_URL, 'https://example.com/mcp'] }).accepted,
      [TRIAL_URL, 'https://example.com/mcp'],
    );
    assert.deepEqual(resolveUrlList({ urls: ['   '] }).accepted, []);
    assert.deepEqual(resolveUrlList({ url: '   ' }).accepted, []);
    const capped = resolveUrlList({
      urls: Array.from({ length: 51 }, (_, index) => `https://example.com/${index}`),
    });
    assert.equal(capped.accepted.length, 50);
    assert.equal(capped.dropped, 1);
  });

  it('charges nothing when the singular url is refused', async () => {
    const runtime = await localRuntime();
    await assert.rejects(() => run({ url: 'https://10.1.2.3/mcp' }, runtime), /Empty run is free/);
    assert.equal(runtime.charges.length, 0);
    assert.equal(runtime.totalChargedUsd(), 0);
    assert.equal(runtime.dataset[0].charged, false);
    const blank = await localRuntime();
    await assert.rejects(() => run({ urls: ['   '] }, blank), /Add at least one MCP server URL/);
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
    assert.equal(input.properties.urls.maxItems, 50);
    assert.deepEqual(Object.keys(pricing), ['server-measured']);
    assert.equal(pricing['server-measured'].eventPriceUsd, 0.005);
    assert.equal(pricing['server-measured'].isPrimaryEvent, true);
    for (const name of ['actor-start', 'apify-actor-start', 'apify-default-dataset-item']) {
      assert.equal(Object.hasOwn(pricing, name), false, name);
    }
    const firstScreen = readme.split('\n## ')[0];
    assert.match(firstScreen, /^## What does MCP Tool Budget do\?\n\nCount the tools an MCP server loads before the first message\./);
    assert.match(firstScreen, /https:\/\/mcp\.apify\.com\/\?tools=epistemedeus\/mcp-tool-budget/);
    assert.match(firstScreen, /replaces the default tool set/);
    assert.equal(firstScreen.includes('\u2014'), false);
    assert.equal(firstScreen.includes('\u2013'), false);
  });
});
