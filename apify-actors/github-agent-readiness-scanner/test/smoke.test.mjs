import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { normalizeRepos, run } from '../src/scan.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const token = `ghp_${'testtokenvalue1234567890'}`;
const plantedKey = `AKIA${'IOSFODNN7EXAMPLE'}`;

function file(content) {
  return {
    type: 'file',
    encoding: 'base64',
    size: Buffer.byteLength(content),
    content: Buffer.from(content).toString('base64'),
  };
}

function repoMeta(extra) {
  return {
    stargazers_count: extra.stars,
    forks_count: extra.forks,
    pushed_at: extra.pushedAt,
    default_branch: 'main',
    private: false,
    license: { spdx_id: 'MIT' },
  };
}

function listen() {
  const state = { seenAuth: false, missedAuth: false };
  const readyFiles = {
    'SKILL.md': file('# Skill\n'),
    'llms.txt': file('# Docs\n'),
    'context7.json': file('{"name":"acme"}\n'),
    'server.json': file('{"name":"Acme"}\n'),
    'package.json': file('{"dependencies":{"left-pad":"*"}}\n'),
    '.env': file(`AWS_KEY=${plantedKey}\n`),
  };
  const legacyFiles = {
    'ai-plugin.json': file('{"name_for_human":"Legacy"}\n'),
  };
  const server = createServer((req, res) => {
    if (req.headers.authorization === `Bearer ${token}`) state.seenAuth = true;
    else state.missedAuth = true;
    const url = new URL(req.url, 'http://127.0.0.1');
    const parts = url.pathname.split('/').filter(Boolean).map(decodeURIComponent);
    const repo = parts[2];
    if (parts.length === 3) {
      if (repo === 'missing') {
        res.writeHead(404, { 'content-type': 'application/json' });
        res.end('{"message":"Not Found"}');
        return;
      }
      const meta = repo === 'legacy'
        ? repoMeta({ stars: 1, forks: 0, pushedAt: '2024-01-01T00:00:00Z' })
        : repoMeta({ stars: 12, forks: 3, pushedAt: '2026-12-01T00:00:00Z' });
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify(meta));
      return;
    }
    const files = repo === 'legacy' ? legacyFiles : readyFiles;
    if (parts[3] === 'contents' && parts.length === 4) {
      const names = Object.keys(files).filter((name) => !name.includes('/'));
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify(names.map((name) => ({ name, type: 'file', path: name, size: 20 }))));
      return;
    }
    const filePath = parts.slice(4).join('/');
    if (!files[filePath]) {
      res.writeHead(404, { 'content-type': 'application/json' });
      res.end('{"message":"Not Found"}');
      return;
    }
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify(files[filePath]));
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => resolve({ server, state }));
  });
}

async function localRuntime(maxChargeUsd) {
  return createRuntime({
    forceLocal: true,
    ignoreEnvLimit: maxChargeUsd == null,
    maxChargeUsd,
  });
}

describe('github agent readiness scanner', () => {
  it('scores a ready repo, a GPT Action repo, and a missing repo without leaking secrets', async () => {
    const { server, state } = await listen();
    try {
      const apiBase = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime();
      await run({
        repos: [
          'acme/ready',
          'https://github.com/acme/ready.git',
          'acme/legacy',
          'acme/missing',
          'not a repo',
        ],
        githubToken: token,
      }, runtime, { apiBase });
      const dumped = JSON.stringify(runtime.dataset);
      assert.equal(dumped.includes(plantedKey), false);
      assert.equal(dumped.includes(token), false);
      assert.equal(state.seenAuth, true);
      assert.equal(state.missedAuth, false);

      const ready = runtime.dataset.find((item) => item.repo === 'acme/ready');
      assert.equal(ready.score, 80);
      assert.equal(ready.grade, 'B');
      assert.equal(ready.stars, 12);
      assert.equal(ready.forks, 3);
      assert.equal(ready.pushedAt, '2026-12-01T00:00:00Z');
      assert.equal(ready.license, 'MIT');
      assert.equal(ready.surfaces.serverJson, true);
      assert.equal(ready.surfaces.skillMd, true);
      assert.equal(ready.surfaces.context7JsonValid, true);
      assert.equal(ready.gptActionMigrationRisk, 'none');
      assert.deepEqual(ready.hygiene.wildcardDependencies, ['left-pad']);
      assert.deepEqual(ready.hygiene.secretFilenames, ['.env']);
      assert.deepEqual(ready.securityAlerts, [{ path: '.env', kind: 'aws_access_key_id' }]);
      assert.ok(ready.fixes.some((line) => line.includes('Pin left-pad')));
      assert.ok(ready.fixes.some((line) => line.includes('Remove .env')));

      const legacy = runtime.dataset.find((item) => item.repo === 'acme/legacy');
      assert.equal(legacy.score, 20);
      assert.equal(legacy.grade, 'F');
      assert.equal(legacy.gptActionMigrationRisk, 'high');
      assert.equal(legacy.surfaces.aiPluginJson, true);
      assert.ok(legacy.fixes.some((line) => line.includes('ai-plugin.json')));

      const missing = runtime.dataset.find((item) => item.repo === 'acme/missing');
      assert.equal(missing.error, 'repo_not_found');
      assert.equal(missing.charged, true);
      const invalid = runtime.dataset.find((item) => item.repo === 'not a repo');
      assert.equal(invalid.error, 'invalid_repo');
      assert.equal(invalid.charged, false);
      assert.equal(runtime.charges.filter((charge) => charge.eventName === 'repo-scanned').length, 3);
      assert.equal(runtime.totalChargedUsd(), 0.055);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('stops before the second repository when the cap covers one scan', async () => {
    const { server } = await listen();
    try {
      const apiBase = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime(0.025);
      await run({
        repos: ['acme/ready', 'acme/legacy'],
        githubToken: token,
      }, runtime, { apiBase });
      assert.equal(runtime.dataset.length, 1);
      assert.equal(runtime.dataset[0].repo, 'acme/ready');
      assert.equal(runtime.totalChargedUsd(), 0.025);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('does not start a run for an unusable list and caps at 100', async () => {
    const runtime = await localRuntime();
    await run({ repos: ['nope'] }, runtime, { apiBase: 'http://127.0.0.1:9' });
    assert.equal(runtime.charges.length, 0);
    assert.equal(runtime.dataset[0].error, 'invalid_repo');
    await assert.rejects(() => run({ repos: [] }, runtime), /Add at least one GitHub repository/);
    const capped = normalizeRepos(Array.from({ length: 101 }, (_, index) => `acme/repo-${index}`));
    assert.equal(capped.accepted.length, 100);
    assert.equal(capped.dropped, 1);
  });

  it('ships a valid Actor manifest and clean public copy', async () => {
    const actor = JSON.parse(await readFile(join(actorDir, '.actor/actor.json'), 'utf8'));
    const input = JSON.parse(await readFile(join(actorDir, '.actor/input_schema.json'), 'utf8'));
    const pricing = JSON.parse(await readFile(join(actorDir, '.actor/pay_per_event.json'), 'utf8'));
    const dataset = JSON.parse(await readFile(join(actorDir, '.actor/dataset_schema.json'), 'utf8'));
    assert.equal(actor.actorSpecification, 1);
    assert.equal(actor.name, 'github-agent-readiness-scanner');
    assert.equal(actor.version, '0.1');
    assert.equal(actor.meta.generatedBy, 'Cursor with Grok 4.7');
    assert.equal(input.properties.githubToken.isSecret, true);
    assert.equal(pricing['actor-start'].eventPriceUsd, 0.01);
    assert.equal(pricing['repo-scanned'].eventPriceUsd, 0.015);
    assert.equal(pricing['repo-scanned'].isPrimaryEvent, true);
    assert.equal(dataset.views.overview.display.component, 'table');
    const banned = ['\u2014', '\u2013', `${String.fromCharCode(36)}49`, `OG${'-'}5`, `OG${'5'}`];
    for (const filePath of await walk(actorDir)) {
      const text = await readFile(filePath, 'utf8');
      for (const tokenText of banned) assert.equal(text.includes(tokenText), false, `${filePath} contains ${tokenText}`);
    }
    const readme = await readFile(join(actorDir, 'README.md'), 'utf8');
    assert.match(readme, /https:\/\/samedaydesk\.com/);
    assert.match(readme, /https:\/\/neomorphic\.io/);
    assert.match(readme, /mcp\.apify\.com/);
  });

  it('runs the entrypoint against the local GitHub API', async () => {
    const { server } = await listen();
    const storage = await mkdtemp(join(tmpdir(), 'repo-scanner-'));
    try {
      const apiBase = `http://127.0.0.1:${server.address().port}`;
      const result = await runMain({
        repos: ['acme/ready'],
        githubToken: token,
      }, storage, apiBase);
      assert.equal(result.code, 0, result.stderr);
      const items = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
      assert.equal(items[0].score, 80);
      assert.equal(JSON.stringify(items).includes(plantedKey), false);
      assert.equal(JSON.stringify(items).includes(token), false);
    } finally {
      await new Promise((resolve) => server.close(resolve));
      await rm(storage, { recursive: true, force: true });
    }
  });
});

function runMain(input, storageDir, apiBase) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, ['src/main.mjs'], {
      cwd: actorDir,
      env: {
        ...process.env,
        APIFY_IS_AT_HOME: '',
        ACTOR_INPUT_JSON: JSON.stringify(input),
        ACTOR_LOCAL_STORAGE_DIR: storageDir,
        ACTOR_MAX_TOTAL_CHARGE_USD: '',
        ACTOR_GITHUB_API_BASE: apiBase,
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
