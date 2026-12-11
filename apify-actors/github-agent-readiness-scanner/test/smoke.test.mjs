import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';
import { createRuntime } from '../src/apify-compat.mjs';
import { LLMS_BYTE_BUDGET, llmsTxtOversized, normalizeRepos, run } from '../src/scan.mjs';

const actorDir = join(dirname(fileURLToPath(import.meta.url)), '..');
const token = `ghp_${'testtokenvalue1234567890'}`;
const plantedKey = `AKIA${'IOSFODNN7EXAMPLE'}`;
const WIRE = 'https://neomorphic.io/lab/wire-check';
const MCP_REPO = 'https://github.com/epistemedeus/mcp-wire-check';
const FRONT_DOOR = 'https://samedaydesk.com/care/buy?offer=agent_front_door';
const WORKFLOW = 'https://samedaydesk.com/checkout?offer=agent_workflow';
const MCP_SERVER = 'https://samedaydesk.com/checkout?offer=agent_mcp_server';

function file(content, size = Buffer.byteLength(content)) {
  return {
    type: 'file',
    encoding: 'base64',
    size,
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
  const completeFiles = {
    'SKILL.md': file('# Skill\n'),
    'llms.txt': file('# Docs\n'),
    'context7.json': file('{"name":"acme"}\n'),
    'server.json': file('{"name":"Acme"}\n'),
    'glama.json': file('{"name":"Acme"}\n'),
    'smithery.yaml': file('startCommand:\n  type: http\n'),
    'AGENTS.md': file('# Agents\n'),
    'CLAUDE.md': file('# Claude\n'),
    'package.json': file('{"dependencies":{"left-pad":"1.0.0"}}\n'),
    '.well-known/ai-catalog.json': file('{"specVersion":"0.9","host":{"displayName":"Acme"}}\n'),
    '.well-known/agent-card.json': file('{"name":"Acme","skills":[],"supportedInterfaces":[]}\n'),
    '.well-known/mcp.json': file('{"transport":"streamable-http"}\n'),
    '.well-known/agent-registration.json': file('{"registrations":[]}\n'),
  };
  const glamaFiles = {
    'glama.json': file('{"name":"Acme"}\n'),
    'SKILL.md': file('# Skill\n'),
    'llms.txt': file('# Docs\n'),
    'context7.json': file('{"name":"acme"}\n'),
    'package.json': file('{"dependencies":{"left-pad":"1.0.0"}}\n'),
    '.well-known/ai-catalog.json': file('{"specVersion":"0.9"}\n'),
    '.well-known/agent-card.json': file('{"name":"Acme"}\n'),
  };
  const catalogs = {
    ready: readyFiles,
    legacy: legacyFiles,
    bloated: { ...readyFiles, 'llms.txt': file('# Docs\n', 100001) },
    boundary: { ...readyFiles, 'llms.txt': file('# Docs\n', 100000) },
    huge: { ...readyFiles, 'llms.txt': { type: 'file', encoding: 'base64', size: 250000, content: '' } },
    complete: completeFiles,
    'glama-only': glamaFiles,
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
    const files = catalogs[repo] || readyFiles;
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

function assertLinks(item) {
  assert.equal(item.wireCheckUrl, WIRE);
  assert.equal(item.mcpWireCheckUrl, MCP_REPO);
  assert.equal(item.repairCatalogUrl, 'https://samedaydesk.com/discovery/wire-repair-catalog.json');
}

describe('github agent readiness scanner', () => {
  it('measures llms.txt against a 100,000 byte budget', () => {
    assert.equal(LLMS_BYTE_BUDGET, 100000);
    assert.equal(llmsTxtOversized({ status: 200, size: 100000, text: '' }), false);
    assert.equal(llmsTxtOversized({ status: 200, size: 100001, text: 'x' }), true);
    assert.equal(llmsTxtOversized({ status: 200, size: null, text: 'a'.repeat(100000) }), false);
    assert.equal(llmsTxtOversized({ status: 200, size: null, text: 'a'.repeat(100001) }), true);
    assert.equal(llmsTxtOversized({ status: 404, size: 200000, text: '' }), false);
    assert.equal(llmsTxtOversized({ status: 200, size: 250000, text: '' }), true);
  });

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
      assert.equal(ready.surfaces.mcpManifest, true);
      assert.equal(ready.surfaces.skillMd, true);
      assert.equal(ready.surfaces.context7JsonValid, true);
      assert.equal(ready.surfaces.agentsMd, false);
      assert.equal(ready.surfaces.claudeMd, false);
      assert.equal(ready.gptActionMigrationRisk, 'none');
      assert.equal(ready.checks.llmsTxtOversized.pass, true);
      assert.equal(ready.repairUsd, 249);
      assert.equal(ready.repairOffer, 'agent_front_door');
      assert.equal(ready.repairCheckoutUrl, FRONT_DOOR);
      assert.equal(ready.charged, true);
      assertLinks(ready);
      assert.deepEqual(ready.hygiene.wildcardDependencies, ['left-pad']);
      assert.deepEqual(ready.hygiene.secretFilenames, ['.env']);
      assert.deepEqual(ready.securityAlerts, [{ path: '.env', kind: 'aws_access_key_id' }]);
      assert.ok(ready.fixes.some((line) => line.includes('Pin left-pad')));
      assert.ok(ready.fixes.some((line) => line.includes('Remove .env')));
      assert.ok(ready.fixes.some((line) => line.includes('AGENTS.md') && line.includes(MCP_REPO) && line.includes(WIRE)));

      const legacy = runtime.dataset.find((item) => item.repo === 'acme/legacy');
      assert.equal(legacy.score, 20);
      assert.equal(legacy.grade, 'F');
      assert.equal(legacy.gptActionMigrationRisk, 'high');
      assert.equal(legacy.surfaces.aiPluginJson, true);
      assert.equal(legacy.repairUsd, 349);
      assert.equal(legacy.repairOffer, 'agent_mcp_server');
      assert.equal(legacy.repairCheckoutUrl, MCP_SERVER);
      assert.ok(legacy.repair.failures.some((failure) => failure.code === 'gpt_action_manifest' && failure.usd === 349));
      assert.ok(legacy.repair.failures.some((failure) => failure.code === 'sep2127_missing_canonical_server_card' && failure.usd === 249 && failure.checkoutUrl === FRONT_DOOR));
      assert.ok(legacy.repair.failures.some((failure) => failure.code === 'a2a_invalid_or_missing_card' && failure.usd === 149 && failure.checkoutUrl === WORKFLOW));
      assert.ok(legacy.fixes.some((line) => line.includes('ai-plugin.json')));
      assertLinks(legacy);

      const missing = runtime.dataset.find((item) => item.repo === 'acme/missing');
      assert.equal(missing.error, 'repo_not_found');
      assert.equal(missing.charged, true);
      assert.equal(missing.repairUsd, null);
      assertLinks(missing);
      const invalid = runtime.dataset.find((item) => item.repo === 'not a repo');
      assert.equal(invalid.error, 'invalid_repo');
      assert.equal(invalid.charged, false);
      assertLinks(invalid);
      assert.deepEqual([...new Set(runtime.charges.map((charge) => charge.eventName))], ['repo-scanned']);
      assert.equal(runtime.charges.filter((charge) => charge.eventName === 'repo-scanned').length, 3);
      assert.equal(runtime.totalChargedUsd(), 0.015);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('flags llms.txt over 100,000 bytes and keeps a file of exactly 100,000', async () => {
    const { server } = await listen();
    try {
      const apiBase = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime();
      await run({
        repos: ['acme/bloated', 'acme/boundary', 'acme/huge', 'acme/complete', 'acme/glama-only'],
        githubToken: token,
      }, runtime, { apiBase });

      const bloated = runtime.dataset.find((item) => item.repo === 'acme/bloated');
      assert.equal(bloated.score, 65);
      assert.equal(bloated.grade, 'C');
      assert.equal(bloated.surfaces.llmsTxt, true);
      assert.equal(bloated.surfaces.llmsTxtOversized, true);
      assert.equal(bloated.checks.llmsTxtOversized.id, 'llms_txt_oversized');
      assert.equal(bloated.checks.llmsTxtOversized.pass, false);
      assert.equal(bloated.checks.llmsTxtOversized.byteLength, 100001);
      assert.match(bloated.checks.llmsTxtOversized.detail, /100,001 bytes > 100,000 byte budget/);
      assert.match(bloated.checks.llmsTxtOversized.detail, /care\/buy\?offer=agent_front_door/);
      assert.ok(bloated.repair.failures.some((failure) => failure.code === 'llms_txt_oversized' && failure.usd === 249 && failure.checkoutUrl === FRONT_DOOR));
      assert.equal(bloated.repairUsd, 249);
      assert.equal(bloated.charged, true);

      const boundary = runtime.dataset.find((item) => item.repo === 'acme/boundary');
      assert.equal(boundary.checks.llmsTxtOversized.pass, true);
      assert.equal(boundary.checks.llmsTxtOversized.byteLength, 100000);
      assert.equal(boundary.score, 80);
      assert.equal(boundary.repair.failures.some((failure) => failure.code === 'llms_txt_oversized'), false);

      const huge = runtime.dataset.find((item) => item.repo === 'acme/huge');
      assert.equal(huge.checks.llmsTxtOversized.byteLength, 250000);
      assert.equal(huge.checks.llmsTxtOversized.pass, false);
      assert.equal(huge.surfaces.llmsTxt, true);
      assert.equal(huge.score, 65);

      const complete = runtime.dataset.find((item) => item.repo === 'acme/complete');
      assert.equal(complete.score, 100);
      assert.equal(complete.grade, 'A');
      assert.equal(complete.surfaces.agentsMd, true);
      assert.equal(complete.surfaces.claudeMd, true);
      assert.equal(complete.surfaces.serverJson, true);
      assert.equal(complete.surfaces.glamaJson, true);
      assert.equal(complete.surfaces.smitheryYaml, true);
      assert.equal(complete.surfaces.wellKnown.aiCatalogJson, true);
      assert.equal(complete.surfaces.wellKnown.agentCardJson, true);
      assert.equal(complete.surfaces.wellKnown.mcpJson, true);
      assert.equal(complete.surfaces.wellKnown.agentRegistrationJson, true);
      assert.equal(complete.repairUsd, null);
      assert.equal(complete.repairOffer, 'keep_it_working');
      assert.equal(complete.repair.recommended.usd, 100);
      assert.equal(complete.repairCheckoutUrl, 'https://samedaydesk.com/care/buy?offer=keep_it_working');
      assert.deepEqual(complete.repair.failures, []);
      assertLinks(complete);

      const glama = runtime.dataset.find((item) => item.repo === 'acme/glama-only');
      assert.equal(glama.surfaces.serverJson, false);
      assert.equal(glama.surfaces.glamaJson, true);
      assert.equal(glama.surfaces.smitheryYaml, false);
      assert.equal(glama.surfaces.mcpManifest, true);
      assert.equal(glama.surfaces.agentsMd, false);
      assert.equal(glama.repairUsd, null);
      assert.equal(glama.repair.failures.some((failure) => failure.code === 'sep2127_missing_canonical_server_card'), false);
      assert.ok(glama.fixes.some((line) => line.includes('AGENTS.md')));
      assert.ok(glama.fixes.some((line) => line.includes('Another MCP manifest')));
      assert.equal(runtime.charges.length, 5);
      assert.equal(runtime.totalChargedUsd(), 0.025);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('stops before the second repository when the cap covers one scan', async () => {
    const { server } = await listen();
    try {
      const apiBase = `http://127.0.0.1:${server.address().port}`;
      const runtime = await localRuntime(0.005);
      await run({
        repos: ['acme/ready', 'acme/legacy'],
        githubToken: token,
      }, runtime, { apiBase });
      assert.equal(runtime.dataset.length, 1);
      assert.equal(runtime.dataset[0].repo, 'acme/ready');
      assert.equal(runtime.dataset[0].charged, true);
      assert.equal(runtime.totalChargedUsd(), 0.005);
      assert.deepEqual(runtime.charges.map((charge) => charge.eventName), ['repo-scanned']);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  });

  it('charges $0 and does not succeed when zero repositories are scanned', async () => {
    const { server } = await listen();
    try {
      const apiBase = `http://127.0.0.1:${server.address().port}`;
      const capped = await localRuntime(0.004);
      await assert.rejects(
        () => run({ repos: ['acme/ready'], githubToken: token }, capped, { apiBase }),
        /No repositories were scanned\. Empty run is free\./,
      );
      assert.equal(capped.totalChargedUsd(), 0);
      assert.equal(capped.dataset.length, 0);
      assert.equal(capped.charges.length, 0);

      const invalidOnly = await localRuntime();
      await assert.rejects(
        () => run({ repos: ['nope'] }, invalidOnly, { apiBase }),
        /No repositories were scanned\. Empty run is free\./,
      );
      assert.equal(invalidOnly.charges.length, 0);
      assert.equal(invalidOnly.totalChargedUsd(), 0);
      assert.equal(invalidOnly.dataset[0].error, 'invalid_repo');
      assert.equal(invalidOnly.dataset[0].charged, false);
      assertLinks(invalidOnly.dataset[0]);

      const empty = await localRuntime();
      await assert.rejects(() => run({ repos: [] }, empty), /Add at least one GitHub repository/);
      assert.equal(empty.charges.length, 0);
      assert.equal(empty.totalChargedUsd(), 0);
      const cappedList = normalizeRepos(Array.from({ length: 101 }, (_, index) => `acme/repo-${index}`));
      assert.equal(cappedList.accepted.length, 100);
      assert.equal(cappedList.dropped, 1);
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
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
    assert.match(actor.description, /\$0\.005/);
    assert.match(actor.description, /100,000/);
    assert.equal(input.properties.githubToken.isSecret, true);
    assert.deepEqual(Object.keys(pricing), ['repo-scanned']);
    assert.equal(pricing['repo-scanned'].eventPriceUsd, 0.005);
    assert.equal(pricing['repo-scanned'].isPrimaryEvent, true);
    assert.equal(pricing['repo-scanned'].isOneTimeEvent, false);
    assert.equal(Object.hasOwn(pricing, 'actor-start'), false);
    assert.equal(Object.hasOwn(pricing, 'apify-actor-start'), false);
    assert.equal(Object.hasOwn(pricing, 'apify-default-dataset-item'), false);
    assert.match(pricing['repo-scanned'].eventDescription, /\$0\.005/);
    assert.equal(dataset.views.overview.display.component, 'table');
    const source = await readFile(join(actorDir, 'src/scan.mjs'), 'utf8');
    assert.equal(source.includes('actor-start'), false);
    assert.equal(source.includes('apify-actor-start'), false);
    assert.equal(source.includes('apify-default-dataset-item'), false);
    const retiredPrice = new RegExp(`(?<![0-9])\\${String.fromCharCode(36)}49(?![0-9])`);
    const banned = ['\u2014', '\u2013', `OG${'-'}5`, `OG${'5'}`];
    for (const filePath of await walk(actorDir)) {
      const text = await readFile(filePath, 'utf8');
      assert.equal(retiredPrice.test(text), false, filePath);
      for (const tokenText of banned) assert.equal(text.includes(tokenText), false, `${filePath} contains ${tokenText}`);
    }
    const readme = await readFile(join(actorDir, 'README.md'), 'utf8');
    assert.match(readme, /\$0\.005/);
    assert.match(readme, /llms_txt_oversized/);
    assert.match(readme, /100,000/);
    assert.match(readme, /AGENTS\.md/);
    assert.match(readme, /CLAUDE\.md/);
    assert.match(readme, /smithery\.yaml/);
    assert.match(readme, /glama\.json/);
    assert.match(readme, new RegExp(WIRE.replace(/[.]/g, '\\.')));
    assert.match(readme, /github\.com\/epistemedeus\/mcp-wire-check/);
    assert.match(readme, /https:\/\/samedaydesk\.com\/care\/buy\?offer=agent_front_door/);
    assert.match(readme, /https:\/\/samedaydesk\.com\/checkout\?offer=agent_workflow/);
    assert.match(readme, /https:\/\/samedaydesk\.com\/checkout\?offer=agent_mcp_server/);
    assert.match(readme, /mcp\.apify\.com/);
    assert.match(readme, /No start fee/);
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
      assert.equal(items[0].charged, true);
      assert.equal(items[0].wireCheckUrl, WIRE);
      assert.equal(JSON.stringify(items).includes(plantedKey), false);
      assert.equal(JSON.stringify(items).includes(token), false);
      const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      assert.equal(charges.length, 1);
      assert.equal(charges[0].eventName, 'repo-scanned');
      assert.equal(charges[0].usd, 0.005);
    } finally {
      await new Promise((resolve) => server.close(resolve));
      await rm(storage, { recursive: true, force: true });
    }
  });

  it('exits non-success with $0 when the entrypoint scans nothing', async () => {
    const storage = await mkdtemp(join(tmpdir(), 'repo-scanner-empty-'));
    try {
      const empty = await runMain({ repos: [] }, storage, 'http://127.0.0.1:9');
      assert.equal(empty.code, 1, empty.stderr);
      assert.match(empty.stderr, /Add at least one GitHub repository/);
      const charges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      const items = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
      assert.deepEqual(charges, []);
      assert.deepEqual(items, []);

      const invalid = await runMain({ repos: ['nope'] }, storage, 'http://127.0.0.1:9');
      assert.equal(invalid.code, 1, invalid.stderr);
      assert.match(invalid.stderr, /Empty run is free/);
      const invalidCharges = JSON.parse(await readFile(join(storage, 'datasets/default/charges.json'), 'utf8'));
      const invalidItems = JSON.parse(await readFile(join(storage, 'datasets/default/items.json'), 'utf8'));
      assert.deepEqual(invalidCharges, []);
      assert.equal(invalidItems.length, 1);
      assert.equal(invalidItems[0].charged, false);
      assert.equal(invalidItems[0].error, 'invalid_repo');
    } finally {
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
