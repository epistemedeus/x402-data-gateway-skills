import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { readdir, readFile, stat } from "node:fs/promises";
import { join } from "node:path";
import test from "node:test";
import { promisify } from "node:util";
import { FORBIDDEN_KEYS, assertNoForbiddenKeys, hashTarget, normalizeKey } from "../src/anonymize.mjs";
import { listSealFiles, packageRoot } from "../scripts/verify.mjs";

const exec = promisify(execFile);

test("seventeen forbidden keys and separator variants fail closed", () => {
  assert.equal(FORBIDDEN_KEYS.length, 17);
  assert.equal(new Set(FORBIDDEN_KEYS.map((key) => normalizeKey(key))).size, 17);
  for (const key of FORBIDDEN_KEYS) {
    assert.throws(() => assertNoForbiddenKeys({ ok: true, [key]: "x" }), /forbidden_key/);
    assert.throws(() => assertNoForbiddenKeys({ nest: [{ [key.toUpperCase()]: 1 }] }), /forbidden_key/);
  }
  for (const key of ["from_address", "user-id", "user_Id", "pay_to", "sourceips", "creation-ip", "kya_sub"]) {
    assert.throws(() => assertNoForbiddenKeys({ [key]: "x" }), /forbidden_key/);
  }
  assert.doesNotThrow(() => assertNoForbiddenKeys({ target_hash: "a".repeat(64), protocol: "registration" }));
});

test("target hash is stable and hides the origin", () => {
  const left = hashTarget("https://Example.com:443/mcp?token=1");
  const right = hashTarget("https://example.com/mcp");
  assert.equal(left, right);
  assert.match(left, /^[0-9a-f]{64}$/);
  assert.notEqual(left, hashTarget("https://example.com/other"));
});

const CODENAMES = [
  /\bmove[\s-]?37\b/i,
  /\bbe-?delusional\b/i,
  /\bhyros\b/i,
  /\bN-(?:LAB|BTY)-\d+\b/,
  /\bH15-BEE\b/,
  /\bAlpha (?:desk|hunt|round)\b/i,
  /\bSol handoff\b/i,
  /\bowner QA\b/i,
  /\bprivate controller\b/i,
  /\bgrand-phase\b/i,
  /\bPilot\b/,
];

const COMPETITORS = /\b(?:hyros|legalzoom|zenbusiness|firstbase|clerky|incfile|swyft|stripe|paypal|adyen|braintree)\b/i;

test("checksum verifier, copy rules, and pack allowlist", async () => {
  const root = packageRoot();
  const verified = await exec(process.execPath, ["scripts/verify.mjs"], { cwd: root });
  const report = JSON.parse(verified.stdout);
  assert.equal(report.ok, true);
  assert.ok(report.https_probes >= 100);
  assert.ok(report.attempted >= 100);
  const npm = await exec("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], { cwd: root });
  const listing = JSON.parse(npm.stdout);
  const files = listing[0].files.map((file) => file.path.replace(/^package\//, ""));
  assert.equal(files.some((file) => file.startsWith("test/") || file.includes("/test/")), false);
  const expected = new Set(["package.json"]);
  const allow = ["LICENSE-CC0", "LICENSE-MIT", "README.md", "SHA256SUMS.json", "bin", "data", "schema", "scripts", "src"];
  async function walk(dir, prefix) {
    for (const name of await readdir(dir, { withFileTypes: true })) {
      if (name.name === "node_modules" || name.name.startsWith(".")) continue;
      const rel = prefix ? `${prefix}/${name.name}` : name.name;
      if (name.isDirectory()) await walk(join(dir, name.name), rel);
      else expected.add(rel);
    }
  }
  for (const entry of allow) {
    const full = join(root, entry);
    const info = await stat(full);
    if (info.isDirectory()) await walk(full, entry);
    else expected.add(entry);
  }
  for (const file of files) assert.ok(expected.has(file), file);
  for (const file of expected) assert.ok(files.includes(file), file);
  const sample = await readFile(join(root, "data/dec11-erc8004-benchmark.json"), "utf8");
  assert.equal(sample.includes("http://") || sample.includes("https://"), false);
  assert.equal(sample.includes("@"), false);
  assert.equal(sample.toLowerCase().includes("0x"), false);
  assert.equal(/\b(?:\d{1,3}\.){3}\d{1,3}\b/.test(sample), false);
  const rels = [...await listSealFiles(root), "SHA256SUMS.json", "package.json"];
  for (const rel of rels) {
    const text = (await readFile(join(root, rel), "utf8")).replace(/x-pilot-qa/ig, "");
    for (const rule of CODENAMES) {
      rule.lastIndex = 0;
      assert.equal(rule.test(text), false, rel);
    }
    COMPETITORS.lastIndex = 0;
    assert.equal(COMPETITORS.test(text), false, rel);
  }
});
