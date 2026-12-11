import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { readdir, readFile, stat } from "node:fs/promises";
import { join } from "node:path";
import { promisify } from "node:util";
import test from "node:test";
import { FORBIDDEN_KEYS, assertNoForbiddenKeys, hashTarget } from "../src/anonymize.mjs";
import { bazaarUrlsFromPage, mcpRemotesFromPage, mppRoutesFromDocument } from "../src/harvest.mjs";
import { summarize } from "../src/probe.mjs";
import { listSealFiles, packageRoot } from "../scripts/verify.mjs";

const exec = promisify(execFile);

test("seventeen forbidden keys fail closed, including nested copies", () => {
  assert.equal(FORBIDDEN_KEYS.length, 17);
  for (const key of FORBIDDEN_KEYS) {
    assert.throws(() => assertNoForbiddenKeys({ ok: true, [key]: "x" }), /forbidden_key/);
    assert.throws(() => assertNoForbiddenKeys({ nest: [{ [key.toUpperCase()]: 1 }] }), /forbidden_key/);
  }
  assert.doesNotThrow(() => assertNoForbiddenKeys({ target_hash: "a".repeat(16), protocol: "x402" }));
});

test("target hash is stable and hides the origin", () => {
  const left = hashTarget("https://Example.com:443/mcp?token=1");
  const right = hashTarget("https://example.com/mcp");
  assert.equal(left, right);
  assert.match(left, /^[0-9a-f]{16}$/);
  assert.notEqual(left, hashTarget("https://example.com/other"));
});

test("registry parsers drop queries and non-remote rows", () => {
  const remotes = mcpRemotesFromPage({
    servers: [{
      server: {
        remotes: [
          { type: "streamable-http", url: "https://example.com/mcp?token=secret" },
          { type: "stdio", url: "https://example.com/skip" },
          { type: "sse", url: "http://example.com/plain" },
        ],
      },
    }],
  });
  assert.deepEqual(remotes, ["https://example.com/mcp"]);
  const resources = bazaarUrlsFromPage({
    items: [{ resource: "https://example.com/paid?buyer=1" }, { resource: "http://example.com/no" }],
  });
  assert.deepEqual(resources, ["https://example.com/paid"]);
  const mpp = mppRoutesFromDocument({
    services: [{
      serviceUrl: "https://example.com/base",
      endpoints: [
        { method: "GET", path: "/v1/search?q=1" },
        { method: "GET", path: "/v1/items" },
      ],
    }],
  });
  assert.equal(mpp.services, 1);
  assert.deepEqual(mpp.routes, ["https://example.com/v1/items"]);
});

test("funnel counts match the rows that were actually probed", () => {
  const summary = summarize([
    { protocol: "x402", verdict: "pass", outcome: "http", failureCodes: [], metrics: { http_402: 1, bazaar_present: 1, expose_payment_required: 1 } },
    { protocol: "mcp", verdict: "fail", outcome: "http", failureCodes: ["sep2127_missing_canonical_server_card"], metrics: { server_card_ok: 0 } },
    { protocol: "a2a", verdict: "unreachable", outcome: "timeout", failureCodes: [], metrics: { elapsed_ms: 6000 } },
  ], 4);
  assert.equal(summary.funnel.harvested, 4);
  assert.equal(summary.funnel.not_attempted, 1);
  assert.equal(summary.funnel.attempted, 3);
  assert.equal(summary.funnel.pass, 1);
  assert.equal(summary.funnel.fail, 1);
  assert.equal(summary.funnel.unreachable, 1);
  assert.equal(summary.funnel.timeout, 1);
  assert.equal(summary.funnel.http_responded, 2);
  assert.equal(summary.byFailure.sep2127_missing_canonical_server_card, 1);
  assert.equal(summary.byProtocol.x402.pass, 1);
  assert.equal(summary.byProtocol.x402.bazaar_present, 1);
});

test("checksum verifier, copy rules, and pack allowlist", async () => {
  const root = packageRoot();
  const verified = await exec(process.execPath, ["scripts/verify.mjs"], { cwd: root });
  const report = JSON.parse(verified.stdout);
  assert.equal(report.ok, true);
  assert.ok(report.attempted >= 1500);
  const npm = await exec("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], { cwd: root });
  const listing = JSON.parse(npm.stdout);
  const files = listing[0].files.map((file) => file.path.replace(/^package\//, ""));
  assert.equal(files.some((file) => file.startsWith("test/") || file.includes("/test/")), false);
  const expected = new Set(["package.json"]);
  const allow = ["LICENSE-CC0", "LICENSE-MIT", "README.md", "SHA256SUMS.json", "data", "schema", "scripts", "src"];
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
  const sample = await readFile(join(root, "data/dec11-live-census.json"), "utf8");
  assert.equal(sample.includes("http://") || sample.includes("https://"), false);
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

test("shipped files omit internal names and third-party brands", async () => {
  const root = packageRoot();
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
