import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('nine MIT skills match their verification cards and the public copy rules', () => {
  const result = spawnSync(process.execPath, ['scripts/verify-clawhub-wave1.mjs'], {
    cwd: root,
    encoding: 'utf8',
  });
  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
  assert.match(result.stdout, /skills 9\/9/);
  assert.match(result.stdout, /posted false/);
  assert.match(result.stdout, /pr_submitted false/);
  assert.match(result.stdout, /github_verified false/);
});
