import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { resolveRepoList, run, TRIAL_REPO } from '../src/scan.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const apiBase = 'https://api.github.test';

function localRuntime() {
  return createRuntime({ forceLocal: true, ignoreEnvLimit: true });
}

function repoResponse() {
  return new Response(JSON.stringify({
    stargazers_count: 2,
    forks_count: 1,
    pushed_at: '2026-01-01T00:00:00Z',
    default_branch: 'main',
    private: false,
    license: { spdx_id: 'MIT' },
  }), { status: 200, headers: { 'content-type': 'application/json' } });
}

describe('github scanner conversion', () => {
  it('accepts a singular repo, falls back to the trial repo, and drops an injected default', () => {
    const fallback = resolveRepoList({});
    assert.equal(fallback.accepted.length, 1);
    assert.equal(`${fallback.accepted[0].owner}/${fallback.accepted[0].repo}`, TRIAL_REPO);
    assert.equal(resolveRepoList(null).accepted.length, 1);
    const one = resolveRepoList({ repo: ' acme/ready ' });
    assert.equal(one.accepted.length, 1);
    assert.equal(one.accepted[0].repo, 'ready');
    const url = resolveRepoList({ repo: 'https://github.com/acme/ready.git' });
    assert.equal(`${url.accepted[0].owner}/${url.accepted[0].repo}`, 'acme/ready');
    const injected = resolveRepoList({ repo: 'acme/ready', repos: [TRIAL_REPO] });
    assert.equal(injected.accepted.length, 1);
    assert.equal(injected.accepted[0].repo, 'ready');
    const kept = resolveRepoList({ repo: TRIAL_REPO, repos: [TRIAL_REPO, 'acme/ready'] });
    assert.deepEqual(kept.accepted.map((item) => item.repo), ['mcp-wire-check', 'ready']);
    const both = resolveRepoList({ repo: 'acme/legacy', repos: ['acme/ready'] });
    assert.deepEqual(both.accepted.map((item) => `${item.owner}/${item.repo}`), ['acme/ready', 'acme/legacy']);
    assert.equal(resolveRepoList({ repos: [] }).accepted.length, 0);
    assert.equal(resolveRepoList({ repo: '   ' }).accepted.length, 0);
    const capped = resolveRepoList({
      repos: Array.from({ length: 101 }, (_, index) => `acme/repo-${index}`),
    });
    assert.equal(capped.accepted.length, 100);
    assert.equal(capped.dropped, 1);
  });

  it('bills one repository for a singular repo and nothing for a rejected line', async () => {
    const runtime = await localRuntime();
    await run({ repo: 'acme/ready' }, runtime, {
      apiBase,
      fetchImpl: async () => repoResponse(),
    });
    assert.equal(runtime.dataset.length, 1);
    assert.equal(runtime.dataset[0].repo, 'acme/ready');
    assert.equal(runtime.dataset[0].charged, true);
    assert.equal(runtime.charges.length, 1);
    assert.equal(runtime.charges[0].eventName, 'repo-scanned');
    assert.equal(runtime.charges[0].usd, 0.005);

    const empty = await localRuntime();
    await assert.rejects(
      () => run({ repo: 'nope' }, empty, { apiBase, fetchImpl: async () => repoResponse() }),
      /Empty run is free/,
    );
    assert.equal(empty.charges.length, 0);
    assert.equal(empty.totalChargedUsd(), 0);
    const blank = await localRuntime();
    await assert.rejects(() => run({ repos: [] }, blank), /Add at least one GitHub repository/);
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
    assert.match(actor.description, /100,000/);
    assert.equal(input.required, undefined);
    assert.equal(input.properties.repo.type, 'string');
    assert.equal(input.properties.repo.default, TRIAL_REPO);
    assert.equal(input.properties.repo.prefill, TRIAL_REPO);
    assert.deepEqual(input.properties.repos.default, [TRIAL_REPO]);
    assert.deepEqual(input.properties.repos.prefill, [TRIAL_REPO]);
    assert.equal(input.properties.githubToken.isSecret, true);
    assert.deepEqual(Object.keys(pricing), ['repo-scanned']);
    assert.equal(pricing['repo-scanned'].eventPriceUsd, 0.005);
    assert.equal(pricing['repo-scanned'].isPrimaryEvent, true);
    for (const name of ['actor-start', 'apify-actor-start', 'apify-default-dataset-item']) {
      assert.equal(Object.hasOwn(pricing, name), false, name);
    }
    const firstScreen = readme.split('\n## ')[0];
    assert.match(firstScreen, /https:\/\/mcp\.apify\.com\/\?tools=epistemedeus\/github-agent-readiness-scanner/);
    assert.match(firstScreen, /replaces the default tool set/);
    assert.equal(firstScreen.includes('\u2014'), false);
    assert.equal(firstScreen.includes('\u2013'), false);
  });
});
