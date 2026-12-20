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
const SKILL_SHA256 = '61ed17f3bc3583af7c2004015bbcec48577397b88d9718a03e14f119fe825272';
const CURL = "page='https://example.com/'\ncurl -q -sS --globoff --max-time 25 --fail-with-body -i \\\n  --variable \"page=$page\" --expand-url 'https://agents.samedaydesk.com/md/{{page:url}}' \\\n  -H 'Accept: application/json' -H 'X-Agent-Ref: openclaw-public-page-markdown'";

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
  assert.match(skill, /^description: Turn one public URL into Markdown/m);
  assert.ok(skill.includes('check the unpaid 402 for GET /read'));
  assert.ok(skill.includes('https://agents.samedaydesk.com/read?url=<url>'));
  assert.ok(skill.includes("Match the exact URL, amount, network, asset and recipient to the caller's authorization."));
  assert.ok(skill.includes('Stop above the authorized cap.'));
  assert.ok(skill.includes('https://agents.samedaydesk.com/openapi.json'));
  assert.ok(skill.includes('A%26B` in a query becomes `A%2526B'));
  assert.equal(skill.split('curl -q ').length - 1, 1);
  assert.match(skill, /npx --yes skills@1\.10\.1 add epistemedeus\/x402-data-gateway-skills --skill public-page-markdown --yes/);
  const readme = read('README.md');
  const rows = readme.split('\n').filter(line => line.includes('`public-page-markdown`'));
  assert.deepEqual(rows, [
    '| `public-page-markdown` | Get a page as Markdown with one free `GET /md/<url>`. Check the source status and text. | For a paid read, check the exact URL, amount, network, asset and recipient against a separate authorization. Never sign a free-limit 402. |',
  ]);
  assert.doesNotMatch(readme, /0\.005\b|(?:\/read\b.*(?:\$\d|\d+\.\d+\s*USDC)|(?:\$\d|\d+\.\d+\s*USDC).*\/read\b)/i);
  assert.ok(readme.includes(CURL.replace('openclaw-public-page-markdown', 'readme-curl')));
  for (const doc of [skill, readme]) {
    for (const term of ['HTTP 200', '`ok: true`', '`sourceOk: true`', 'source `status` in the 200s', '`error: null`', 'nonempty `markdown`']) {
      assert.ok(doc.includes(term), term);
    }
  }
  assert.ok(skill.includes('Leave the response unsigned.'));
  assert.ok(skill.includes('`capture.bodyTruncated`'));
  assert.ok(skill.includes('report that no readable content was returned'));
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
