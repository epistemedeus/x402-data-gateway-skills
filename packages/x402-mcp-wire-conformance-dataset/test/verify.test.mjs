import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readdir, readFile, stat, unlink } from 'node:fs/promises';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { HASHED, verifyPackage } from '../scripts/verify.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repoRoot = path.resolve(root, '../..');
const sofaDir = path.join(repoRoot, 'distribution/sofa-tils');

const words = (codes) => new RegExp(`\\b${String.fromCodePoint(...codes)}\\b`, 'i');
const textOf = (codes) => String.fromCodePoint(...codes).toLowerCase();

const wordNeedles = [
  [80, 105, 108, 111, 116],
  [71, 114, 111, 107],
  [78, 101, 111, 110],
  [79, 112, 117, 115],
  [72, 121, 114, 111, 115],
  [83, 111, 108],
].map(words);

const phraseNeedles = [
  [80, 108, 97, 110, 32, 51, 53],
  [77, 111, 118, 101, 32, 51, 55],
  [83, 116, 114, 105, 112, 101, 32, 65, 116, 108, 97, 115],
  [78, 101, 111, 109, 111, 114, 112, 104, 105, 99, 32, 76, 76, 67],
  [76, 101, 103, 97, 108, 90, 111, 111, 109],
  [90, 101, 110, 66, 117, 115, 105, 110, 101, 115, 115],
  [70, 105, 114, 115, 116, 98, 97, 115, 101],
  [67, 108, 101, 114, 107, 121],
  [68, 111, 111, 108, 97],
  [67, 111, 105, 110, 71, 101, 99, 107, 111],
  [66, 105, 116, 114, 101, 102, 105, 108, 108],
  [65, 112, 105, 102, 121],
  [71, 108, 97, 115, 115, 110, 111, 100, 101],
  [71, 101, 111, 112, 114, 105, 109, 105, 116, 105, 118, 101, 115],
  [78, 97, 110, 115, 101, 110],
  [66, 114, 97, 118, 101, 32, 83, 101, 97, 114, 99, 104],
].map(textOf);

const emDash = String.fromCodePoint(0x2014);
const enDash = String.fromCodePoint(0x2013);
const price = String.fromCodePoint(36, 52, 57);
const usd = String.fromCodePoint(52, 57, 32, 85, 83, 68);
const allowedEmail = ['contact', 'neomorphic.io'].join('@');

async function filesUnder(dir) {
  const out = [];
  let names;
  try {
    names = await readdir(dir);
  } catch (error) {
    if (error.code === 'ENOENT') return out;
    throw error;
  }
  for (const name of names) {
    if (name === 'node_modules' || name.startsWith('.')) continue;
    const full = path.join(dir, name);
    const info = await stat(full);
    if (info.isDirectory()) out.push(...await filesUnder(full));
    else out.push(full);
  }
  return out;
}

function scan(rel, text) {
  const problems = [];
  if (text.includes(emDash) || text.includes(enDash)) problems.push('dash');
  if (new RegExp(price + '(?!\\d)').test(text) || text.includes(price + '.00') || text.includes(usd)) {
    problems.push('price');
  }
  const folded = text.toLowerCase();
  for (const phrase of phraseNeedles) {
    if (folded.includes(phrase)) problems.push(`phrase:${phrase}`);
  }
  for (const needle of wordNeedles) {
    needle.lastIndex = 0;
    if (needle.test(text)) problems.push(`word:${needle}`);
  }
  const emails = text.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g) || [];
  for (const email of emails) {
    if (email.toLowerCase() !== allowedEmail) problems.push(`email:${email}`);
  }
  assert.deepEqual(problems, [], rel);
}

test('schema, hashes, hygiene, and headline counts', async () => {
  const report = await verifyPackage(root);
  assert.equal(report.validators, 0);
  assert.equal(report.mpp_services, 141);
  assert.equal(report.bazaar_resources, 48532);
  assert.equal(report.files, HASHED.length);
});

test('public files stay free of dashes, prices, and other operators', async () => {
  const paths = await filesUnder(root);
  assert.ok(paths.length > 0);
  for (const full of paths) scan(path.relative(root, full), await readFile(full, 'utf8'));
});

test('npm pack ships only the public files', async () => {
  const stdout = execFileSync('npm', ['pack', '--dry-run', '--json', '--ignore-scripts'], {
    cwd: root,
    encoding: 'utf8',
  });
  const parsed = JSON.parse(stdout.slice(stdout.indexOf('[')));
  const packed = parsed[0].files.map((file) => file.path.replace(/^package\//, '')).sort();
  const expected = [
    'LICENSE-CC0',
    'LICENSE-MIT',
    'README.md',
    'SHA256SUMS.json',
    'package.json',
    ...HASHED.filter((rel) => rel !== 'LICENSE-CC0' && rel !== 'LICENSE-MIT' && rel !== 'README.md'),
  ].sort();
  assert.deepEqual(packed, expected);
  for (const name of await readdir(root)) {
    if (name.endsWith('.tgz')) await unlink(path.join(root, name));
  }
});

test('SOFA notes are sealed when this package sits in the monorepo', async () => {
  const info = await stat(sofaDir).catch((error) => {
    if (error.code === 'ENOENT') return null;
    throw error;
  });
  if (!info) return;
  const names = (await readdir(sofaDir)).sort();
  assert.deepEqual(names, [
    '01-x402-8192b-header-overflow.md',
    '02-browser-cors-payment-required.md',
    '03-sep-2127-server-card-migration.md',
    '04-stripe-checkout-metadata-non-cascade.md',
    'manifest.json',
  ]);
  const manifest = JSON.parse(await readFile(path.join(sofaDir, 'manifest.json'), 'utf8'));
  assert.equal(manifest.posted, false);
  assert.equal(manifest.algorithm, 'sha256');
  const listed = manifest.files.map((file) => file.path);
  assert.deepEqual(listed, names.filter((name) => name.endsWith('.md')));
  for (const file of manifest.files) {
    const bytes = await readFile(path.join(sofaDir, file.path));
    assert.equal(bytes.length, file.bytes, file.path);
    assert.equal(createHash('sha256').update(bytes).digest('hex'), file.sha256, file.path);
    scan(file.path, bytes.toString('utf8'));
  }
  scan('manifest.json', await readFile(path.join(sofaDir, 'manifest.json'), 'utf8'));
});
