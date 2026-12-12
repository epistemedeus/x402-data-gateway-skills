import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const EM = '\u2014';
const EN = '\u2013';
const SKILL_SHA256 = 'a476a10d74381b727fd33c4997619d9ef0bd32c10b6767d7f9e63e7a6ba2694f';
const CURL = 'curl -sS -H "X-Agent-Ref: openclaw-public-page-markdown" "https://agents.samedaydesk.com/md/<url>"';

const PRIOR = [
  {
    name: 'web-extract',
    description: 'Read credential-free public webpages as structured JSON or clean LLM-ready Markdown. Use GET /extract for one public HTTPS page, one bounded POST /extract/batch for 2 to 5 caller-supplied public HTTPS URLs with explicit desired fields, or GET /read for Markdown. A caller may explicitly request a one-item batch. Do not use for authenticated or private-network content.',
    files: ['SKILL.md'],
  },
  {
    name: 'page-change',
    description: 'Offline compare of two extract-batch JSON field snapshots. Use when the caller already has two delivered POST /extract/batch JSON files and wants selected-field diffs without fetching, paying, retrying, or scheduling. Do not use to purchase a second observation. Free POST /recipes/page-change returns charged: false and is not a paid SKU.',
    files: ['SKILL.md'],
  },
  {
    name: 'explicit-record',
    description: 'Project already-held SameDayDesk GET /extract or POST /extract/batch JSON into buyer-named records using explicit JSON Pointers and a local JSON Schema. Use when the caller already has observation JSON plus mapping and schema files. Do not fetch, pay, infer entities, or treat payment as useful output. Partial, missing, ambiguous, and invalid outcomes stay explicit.',
    files: ['SKILL.md'],
  },
  {
    name: 'route-lock-receipt',
    description: 'Map an unpaid merchant challenge into a route-lock receipt a later process can read.',
    files: [
      'SKILL.md',
      'LICENSE',
      'references/LICENSE',
      'references/SOURCE-NOTICE.txt',
      'references/manifest.json',
      'references/pins.json',
      'scripts/lock-and-capture.mjs',
      'scripts/run-task.mjs',
      'scripts/http-boundary.mjs',
      'scripts/map-challenge.mjs',
      'scripts/package-cache.mjs',
      'scripts/read-receipt.mjs',
      'scripts/receipt.mjs',
      'scripts/time.mjs',
    ],
  },
];

function read(relative) {
  return fs.readFileSync(path.join(root, relative), 'utf8');
}

test('skills index keeps the four catalog entries and adds public-page-markdown', () => {
  const indexText = read('.well-known/skills/index.json');
  assert.equal(indexText.includes(EM), false);
  assert.equal(indexText.includes(EN), false);
  const index = JSON.parse(indexText);
  assert.deepEqual(Object.keys(index), ['skills']);
  assert.equal(index.skills.length, 5);
  assert.deepEqual(index.skills.slice(0, 4), PRIOR);
  const added = index.skills[4];
  assert.equal(added.name, 'public-page-markdown');
  assert.deepEqual(added.files, ['SKILL.md']);
  assert.equal(Object.keys(added).sort().join(','), 'description,files,name');
  const skill = read('skills/public-page-markdown/SKILL.md');
  const front = skill.match(/^---\n([\s\S]+?)\n---\n/);
  assert.ok(front);
  const description = front[1].match(/^description: (.+)$/m)[1];
  assert.equal(added.description, description);
  assert.ok(description.length > 0 && description.length <= 1024);
});

test('public-page-markdown frontmatter, curl, upgrade path, and zero em dashes', () => {
  const relative = 'skills/public-page-markdown/SKILL.md';
  const bytes = fs.readFileSync(path.join(root, relative));
  const skill = bytes.toString('utf8');
  assert.equal(createHash('sha256').update(bytes).digest('hex'), SKILL_SHA256);
  assert.equal(skill.includes(EM), false, 'em dash');
  assert.equal(skill.includes(EN), false, 'en dash');
  assert.match(skill, /^---\nname: public-page-markdown\n/);
  assert.match(skill, /^description: .+/m);
  assert.match(skill, /^license: MIT$/m);
  assert.match(skill, /metadata:\n {2}author: neomorphic/);
  assert.match(skill, /openclaw:\n {4}category: research/);
  assert.ok(skill.includes('# Read a public page as Markdown'));
  assert.ok(skill.includes(CURL));
  assert.match(skill, /X-Agent-Ref/);
  assert.match(skill, /\/md\//);
  assert.match(skill, /X-Free-Calls-Remaining/);
  assert.doesNotMatch(skill, /0\.005\b|auto(?:matically)?[ -]?pay\b|pay automatically\b/i);
  assert.match(skill, /^description: .*check the unpaid 402 for GET \/read\./m);
  assert.ok(skill.includes('| One paid Markdown read | `GET https://agents.samedaydesk.com/read?url=<url>` | Check the unpaid 402 for this exact URL. Match the amount, network, asset and recipient to a separate authorization. Stop if the offer exceeds the authorized cap. |'));
  assert.match(skill, /epistemedeus\/ai-web-markdown-lead-extractor/);
  assert.match(skill, /https:\/\/agents\.samedaydesk\.com\/mcp\/compact/);
  assert.match(skill, /npx --yes skills@1\.10\.1 add epistemedeus\/x402-data-gateway-skills --skill public-page-markdown --yes/);
  const readme = read('README.md');
  const rows = readme.split('\n').filter(line => line.includes('`public-page-markdown`'));
  assert.deepEqual(rows, [
    '| `public-page-markdown` | Send one free `GET /md/<url>` with `X-Agent-Ref`. Stop at the free-call headers. Never sign a free-limit 402. | For `GET /read`, check the unpaid 402 for the exact URL. Match amount, network, asset and recipient to separate authorization. Stop above the authorized cap. Other options include Apify `epistemedeus/ai-web-markdown-lead-extractor` and `https://agents.samedaydesk.com/mcp/compact`. |',
  ]);
  assert.doesNotMatch(readme, /0\.005\b|(?:\/read\b.*(?:\$\d|\d+\.\d+\s*USDC)|(?:\$\d|\d+\.\d+\s*USDC).*\/read\b)/i);
  assert.match(skill, /That response is the page\. Leave it unsigned\./);
  assert.match(skill, /free_trial_exhausted.*no `PAYMENT-REQUIRED` header\. Do not sign it\./);
  assert.match(skill, /^## Request$[\s\S]*^## Stop on the free call$[\s\S]*^## Upgrade$/m);
  assert.equal(readme.includes(EM), false);
  assert.ok(readme.startsWith('[![MCP Tool Budget](https://api.neomorphic.io/api/lab/v1/mcp-budget-badge.svg?url=https%3A%2F%2Fagents.samedaydesk.com%2Fmcp%2Fcompact)](https://api.neomorphic.io/api/lab/v1/mcp-budget?url=https%3A%2F%2Fagents.samedaydesk.com%2Fmcp%2Fcompact)\n'));
  const testText = read('tests/public-page-markdown.test.mjs');
  assert.equal(testText.includes(EM), false);
  assert.equal(testText.includes(EN), false);
});

test('the four existing skill directories stay untouched', () => {
  const web = read('skills/web-extract/SKILL.md');
  assert.match(web, /^name: web-extract$/m);
  assert.match(web, /walletless trial discovery/);
  assert.equal(web.includes('openclaw-public-page-markdown'), false);
  for (const name of ['page-change', 'explicit-record', 'route-lock-receipt']) {
    assert.equal(fs.existsSync(path.join(root, 'skills', name)), false, name);
  }
  const diff = spawnSync('git', [
    'diff',
    '--exit-code',
    'HEAD',
    '--',
    'skills/web-extract',
    'skills/page-change',
    'skills/explicit-record',
    'skills/route-lock-receipt',
  ], { cwd: root, encoding: 'utf8' });
  assert.equal(diff.status, 0, diff.stdout + diff.stderr);
});
