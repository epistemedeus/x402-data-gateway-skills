#!/usr/bin/env node
/**
 * Wave 1 check for the nine MIT skills.
 * Confirms verification-card fingerprints, pinned installers, copy hygiene,
 * context7.json, and the local A2A / ERC-8004 files.
 */
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const failures = [];

const SKILLS = [
  'a2a-card-lint',
  'acp-feed-lint',
  'agent-storefront-lint',
  'mcp-registry-lint',
  'mcp-wire-check',
  'webmcp-lint',
  'x402-bazaar-check',
  'x402-cors-and-tags-check',
  'x402-wire-watch',
];

const EM = '\u2014';
const EN = '\u2013';
const PRICE = new RegExp('\\$' + '49(?:\\.00)?\\b');
const BAD_EMAILS = ['contact@' + 'samedaydesk.com', 'support@' + 'ein.llc'];
const OTHER_BRAND = 'Neomorphic' + ' LLC';
const FLOATING = '@' + 'latest';

const EN_ALLOW = new Set([
  'skills/public-careers-board/scripts/cli.mjs',
  'plugins/public-careers-board/skills/public-careers-board/scripts/cli.mjs',
  'skills/samedaydesk-machine-commerce/SKILL.md',
]);

const BRAND_ALLOW = new Set([
  'skills/public-careers-board/LICENSE',
  'skills/public-careers-board/references/source-notice.txt',
  'plugins/public-careers-board/LICENSE',
  'plugins/public-careers-board/skills/public-careers-board/LICENSE',
  'plugins/public-careers-board/skills/public-careers-board/references/source-notice.txt',
  'skills/received-useful-work/LICENSE',
  'skills/received-useful-work/references/LICENSE.txt',
  'skills/received-useful-work/references/task-distribution-source-notice.txt',
  'skills/received-useful-work/scripts/task-distribution/delivery-contracts/LICENSE',
]);

const WAVE_PREFIXES = [
  'fixtures/',
  'templates/',
  '.well-known/',
  'distribution/',
  'skills/neomorphic-lab-doctor/',
  'actions/mpp-and-ucp-check/',
  ...SKILLS.flatMap((skill) => [`skills/${skill}/`, `actions/${skill}/`]),
];
const WAVE_FILES = new Set(['README.md', 'context7.json']);

const COMPETITORS = [
  'Stripe Atlas',
  'LegalZoom',
  'Firstbase',
  'Clerky',
  'ZenBusiness',
  'Doola',
  'Payoneer',
  'Northwest Registered Agent',
];

const CONTEXT7_KEYS = new Set([
  '$schema',
  'projectTitle',
  'description',
  'folders',
  'excludeFolders',
  'excludeFiles',
  'includeExtensions',
  'rules',
  'previousVersions',
  'branch',
  'disallow',
  'redirect',
  'url',
  'public_key',
]);

function fail(message) {
  failures.push(message);
}

function rel(file) {
  return path.relative(root, file).split(path.sep).join('/');
}

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (name === '.git' || name === 'node_modules' || name === '__pycache__' || name === '.pytest_cache') continue;
    const abs = path.join(dir, name);
    const info = statSync(abs);
    if (info.isDirectory()) walk(abs, out);
    else if (info.isFile()) out.push(abs);
  }
  return out;
}

function readText(file) {
  const bytes = readFileSync(file);
  if (bytes.includes(0)) return null;
  return bytes.toString('utf8');
}

function sha256(bytes) {
  return createHash('sha256').update(bytes).digest('hex');
}

function isWaveSurface(relative) {
  const base = relative.split('/').pop();
  if (base.startsWith('test_') && base.endsWith('.py')) return false;
  if (base.endsWith('.test.mjs') || base.endsWith('.test.js')) return false;
  return WAVE_FILES.has(relative) || WAVE_PREFIXES.some((prefix) => relative.startsWith(prefix));
}

function unpinned(text) {
  const hits = [];
  const pipe = /\b(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash|zsh|python3?|node)\b/;
  if (pipe.test(text)) hits.push('piped-remote-installer');
  if (text.includes(FLOATING)) hits.push(FLOATING);
  const mutable = /https?:\/\/(?:raw\.githubusercontent\.com\/[^/\s)]+\/[^/\s)]+\/(?:main|master|HEAD)\/|github\.com\/epistemedeus\/x402-data-gateway-skills\/(?:blob|tree)\/(?:main|master|HEAD)\/)/;
  if (mutable.test(text)) hits.push('mutable-git-ref');
  for (const line of text.split('\n')) {
    const match = line.match(/\bnpx\b(.*)$/);
    if (!match) continue;
    const tokens = match[1].trim().split(/\s+/).filter(Boolean);
    let index = 0;
    while (index < tokens.length && tokens[index].startsWith('-')) index += 1;
    const pkg = (tokens[index] || '').replace(/[),.;]+$/, '');
    if (!/^[A-Za-z@]/.test(pkg)) continue;
    if (!/@\d/.test(pkg)) hits.push(`npx ${pkg}`);
  }
  return hits;
}

function loadJson(relative) {
  const abs = path.join(root, relative);
  if (!existsSync(abs)) {
    fail(`missing ${relative}`);
    return null;
  }
  try {
    return JSON.parse(readFileSync(abs, 'utf8'));
  } catch (error) {
    fail(`${relative} is not valid JSON: ${error.message}`);
    return null;
  }
}

const files = walk(root);
const texts = new Map();
for (const file of files) {
  const text = readText(file);
  if (text !== null) texts.set(rel(file), text);
}

const seenEn = new Set();
const seenBrand = new Set();
for (const [relative, text] of texts) {
  if (text.includes(EM)) fail(`${relative} contains an em dash`);
  if (text.includes(EN)) {
    if (EN_ALLOW.has(relative)) seenEn.add(relative);
    else fail(`${relative} contains an en dash`);
  }
  if (text.includes(OTHER_BRAND)) {
    if (BRAND_ALLOW.has(relative)) seenBrand.add(relative);
    else fail(`${relative} contains a non-canonical legal name`);
  }
  if (PRICE.test(text)) fail(`${relative} contains the retired price fixture`);
  for (const email of BAD_EMAILS) {
    if (text.includes(email)) fail(`${relative} contains ${email}`);
  }
  if (!isWaveSurface(relative)) continue;
  for (const hit of unpinned(text)) fail(`${relative} has an unpinned installer (${hit})`);
  for (const name of COMPETITORS) {
    if (text.includes(name)) fail(`${relative} mentions ${name}`);
  }
  if (/\bWise\b/.test(text)) fail(`${relative} mentions Wise`);
}
for (const relative of EN_ALLOW) {
  if (!seenEn.has(relative)) fail(`sealed en dash file missing from tree: ${relative}`);
}
for (const relative of BRAND_ALLOW) {
  if (!seenBrand.has(relative)) fail(`sealed legal-name file missing from tree: ${relative}`);
}

const manifest = loadJson('distribution/clawhub-verification-manifest.json');
const manifestBySkill = new Map();
if (manifest) {
  if (manifest.schema !== 'neomorphic.clawhub-verification-manifest.v1') fail('verification manifest schema');
  if (manifest.algorithm !== 'sha256') fail('verification manifest algorithm');
  if (manifest.cliPin !== 'skills@1.10.1') fail('verification manifest cli pin');
  if (manifest.contact !== 'contact@neomorphic.io') fail('verification manifest contact');
  if (!Array.isArray(manifest.skills) || manifest.skills.length !== SKILLS.length) fail('verification manifest skill count');
  for (const row of manifest.skills || []) manifestBySkill.set(row.skill, row);
}

for (const skill of SKILLS) {
  const cardPath = `skills/${skill}/verification-card.json`;
  const card = loadJson(cardPath);
  const directory = path.join(root, 'skills', skill);
  const content = [];
  for (const file of walk(directory)) {
    if (path.basename(file) === 'verification-card.json') continue;
    const relative = path.relative(directory, file).split(path.sep).join('/');
    content.push({ path: relative, sha256: sha256(readFileSync(file)) });
  }
  content.sort((left, right) => left.path.localeCompare(right.path));
  const fingerprint = sha256(Buffer.from(content.map((row) => `${row.path}:${row.sha256}`).join('\n')));
  if (!card) continue;
  if (card.schema !== 'neomorphic.clawhub-verification-card.v1') fail(`${cardPath} schema`);
  if (card.skill !== skill) fail(`${cardPath} skill name`);
  if (card.license !== 'MIT') fail(`${cardPath} license`);
  if (card.contact !== 'contact@neomorphic.io') fail(`${cardPath} contact`);
  if (card.algorithm !== 'sha256') fail(`${cardPath} algorithm`);
  if (card.cliPin !== 'skills@1.10.1') fail(`${cardPath} cli pin`);
  if (JSON.stringify(card.files) !== JSON.stringify(content)) fail(`${cardPath} file hashes do not match bytes`);
  if (card.fingerprint !== fingerprint) fail(`${cardPath} fingerprint does not match bytes`);
  const skillDoc = texts.get(`skills/${skill}/SKILL.md`) || '';
  if (!skillDoc.includes('npx --yes skills@1.10.1 add')) fail(`${skill} install command is not pinned`);
  if (skillDoc.includes('npx skills add')) fail(`${skill} still has an unpinned skills CLI command`);
  const row = manifestBySkill.get(skill);
  const cardBytes = readFileSync(path.join(root, cardPath));
  const cardHash = sha256(cardBytes);
  if (!row) fail(`manifest missing ${skill}`);
  else {
    if (row.card !== cardPath) fail(`manifest path for ${skill}`);
    if (row.sha256 !== cardHash) fail(`manifest sha256 for ${skill}`);
    if (row.fingerprint !== fingerprint) fail(`manifest fingerprint for ${skill}`);
  }
}

const context7 = loadJson('context7.json');
if (context7) {
  for (const key of Object.keys(context7)) {
    if (!CONTEXT7_KEYS.has(key)) fail(`context7.json has unsupported key ${key}`);
  }
  if (context7.$schema !== 'https://context7.com/schema/context7.json') fail('context7.json $schema');
  if (typeof context7.projectTitle !== 'string' || context7.projectTitle.length < 1 || context7.projectTitle.length > 100) {
    fail('context7.json projectTitle length');
  }
  if (typeof context7.description !== 'string' || context7.description.length < 10 || context7.description.length > 500) {
    fail('context7.json description length');
  }
  if (!Array.isArray(context7.folders) || new Set(context7.folders).size !== context7.folders.length) {
    fail('context7.json folders must be a unique array');
  }
  for (const skill of SKILLS) {
    if (!context7.folders.includes(`skills/${skill}`)) fail(`context7.json missing skills/${skill}`);
    if (!context7.folders.includes(`actions/${skill}`)) fail(`context7.json missing actions/${skill}`);
  }
  for (const folder of context7.folders || []) {
    const abs = path.join(root, folder);
    if (!existsSync(abs) || !statSync(abs).isDirectory()) fail(`context7.json folder missing: ${folder}`);
  }
  if (context7.excludeFolders) {
    if (!Array.isArray(context7.excludeFolders) || new Set(context7.excludeFolders).size !== context7.excludeFolders.length) {
      fail('context7.json excludeFolders must be a unique array');
    }
  }
  if (!Array.isArray(context7.rules) || context7.rules.length < 1 || context7.rules.length > 50) fail('context7.json rules');
  for (const rule of context7.rules || []) {
    if (typeof rule !== 'string' || rule.length < 1 || rule.length > 255) fail('context7.json rule length');
  }
  if ('public_key' in context7) fail('context7.json must not carry a credential');
}

const card = loadJson('.well-known/agent-card.json');
const registration = loadJson('.well-known/agent-registration.json');
const readiness = loadJson('distribution/a2a-github-verified-readiness.json');

if (registration) {
  if (registration.type !== 'https://eips.ethereum.org/EIPS/eip-8004#registration-v1') fail('ERC-8004 type');
  for (const key of ['name', 'description', 'image']) {
    if (typeof registration[key] !== 'string' || !registration[key].trim()) fail(`ERC-8004 ${key}`);
  }
  if (!Array.isArray(registration.services) || registration.services.length < 1) fail('ERC-8004 services');
  for (const service of registration.services || []) {
    if (typeof service.name !== 'string' || !service.name) fail('ERC-8004 service name');
    if (typeof service.endpoint !== 'string' || !service.endpoint.startsWith('https://')) fail('ERC-8004 service endpoint');
  }
  if (typeof registration.x402Support !== 'boolean') fail('ERC-8004 x402Support');
  if (typeof registration.active !== 'boolean') fail('ERC-8004 active');
  if (!Array.isArray(registration.registrations)) fail('ERC-8004 registrations');
  if (registration.registrations.length !== 0) fail('ERC-8004 registrations must stay empty until an agentId is minted');
  if (registration.github_verified === true) fail('ERC-8004 must not claim github_verified');
}

if (readiness) {
  if (readiness.posted !== false) fail('posted must be false');
  if (readiness.pr_submitted !== false) fail('pr_submitted must be false');
  if (readiness.github_verified !== false) fail('github_verified must be false');
  if (readiness.contact !== 'contact@neomorphic.io') fail('readiness contact');
  if (readiness.repository !== 'https://github.com/epistemedeus/x402-data-gateway-skills') fail('readiness repository');
  if (!existsSync(path.join(root, readiness.agentCard || ''))) fail('readiness agent card path');
  if (!existsSync(path.join(root, readiness.erc8004Registration || ''))) fail('readiness registration path');
  if (!Array.isArray(readiness.solSteps) || readiness.solSteps.length < 1) fail('readiness sol steps');
  for (const step of readiness.solSteps || []) {
    if (typeof step !== 'string' || !step.trim()) fail('readiness sol step');
  }
}

if (card) {
  const python = [
    'import json, sys',
    'sys.path.insert(0, "actions/a2a-card-lint")',
    'import a2a_card_lint as lint',
    'card = json.load(open(".well-known/agent-card.json", encoding="utf-8"))',
    'report = {"findings": [], "unitsCatalog": None}',
    'lint.lint_card(report, card, "local-file")',
    'errors = [item for item in report["findings"] if item.get("severity") == "error"]',
    'print(json.dumps({"errors": errors}))',
  ].join('\n');
  const result = spawnSync('python3', ['-c', python], { cwd: root, encoding: 'utf8' });
  if (result.status !== 0) fail(`a2a card lint failed to run: ${result.stderr}`);
  else {
    const parsed = JSON.parse(result.stdout);
    for (const error of parsed.errors) fail(`a2a card ${error.code}: ${error.message}`);
  }
  const ids = (card.skills || []).map((skill) => skill.id);
  for (const skill of SKILLS) {
    if (!ids.includes(skill)) fail(`agent card missing skill ${skill}`);
  }
}

loadJson('package.json');

if (failures.length) {
  for (const message of failures) process.stderr.write(`FAIL ${message}\n`);
  process.stderr.write(`wave1 ${failures.length} failure(s)\n`);
  process.exit(1);
}

process.stdout.write('wave1 ok\n');
process.stdout.write(`skills 9/9\n`);
process.stdout.write('verification-cards match file bytes\n');
process.stdout.write('unpinned-installers 0\n');
process.stdout.write('retired-price-fixture 0\n');
process.stdout.write('noncanonical-email 0\n');
process.stdout.write('em-dash 0\n');
process.stdout.write(`en-dash-outside-allowlist 0\n`);
process.stdout.write(`sealed-en-dash-files ${EN_ALLOW.size}\n`);
process.stdout.write(`sealed-legal-name-files ${BRAND_ALLOW.size}\n`);
process.stdout.write('competitor-mentions 0\n');
process.stdout.write('context7.json valid\n');
process.stdout.write('agent-card lint errors 0\n');
process.stdout.write('posted false\n');
process.stdout.write('pr_submitted false\n');
process.stdout.write('github_verified false\n');
