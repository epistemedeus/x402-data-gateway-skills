import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import {
  codenameNeedles,
  competitorNeedles,
  createRng,
  DEFAULT_SEED,
  deriveSeed,
  hasDash,
  tierLeak,
  tierToken,
} from "../src/prng.mjs";
import {
  buildSuiteACases,
  flagDroppedOperationalKey,
  flagLivemodeLeak,
  flagTraceparentSkip,
} from "../src/suite-a-attribution.mjs";
import { buildUrlCases, flagConsequentialGet, flagSixToFourAllow } from "../src/suite-b-url-openapi.mjs";
import { auditCard, auditCatalog, CANONICAL_SPEC_VERSION, publicCopyProblems } from "../src/suite-c-crosshost-copy.mjs";

const root = dirname(dirname(fileURLToPath(import.meta.url)));

function walk(dir, acc = []) {
  for (const name of readdirSync(dir)) {
    if (name === "node_modules" || name === ".git") continue;
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path, acc);
    else acc.push(path);
  }
  return acc;
}

test("the same seed repeats the generated cases", () => {
  const first = buildSuiteACases(DEFAULT_SEED);
  const second = buildSuiteACases(DEFAULT_SEED);
  assert.deepEqual(first, second);
  for (const key of ["f1", "f2", "f4", "f5", "f6", "f7"]) {
    assert.equal(first[key].length, 500);
  }
  const urls = buildUrlCases(DEFAULT_SEED);
  assert.deepEqual(urls, buildUrlCases(DEFAULT_SEED));
  assert.ok(urls.length >= 2200);
  const rngA = createRng(deriveSeed(DEFAULT_SEED, "self"));
  const rngB = createRng(deriveSeed(DEFAULT_SEED, "self"));
  assert.equal(rngA.hex(8), rngB.hex(8));
});

test("the five bad stubs are flagged and the five correct stubs are not", () => {
  assert.equal(flagSixToFourAllow(() => ({ blocked: false, allowCall: true })).flagged, true);
  assert.equal(flagLivemodeLeak({ buyerMetrics: [{ id: "cs_test_fixture" }] }).flagged, true);
  assert.equal(flagTraceparentSkip(() => {}).flagged, true);
  assert.equal(flagConsequentialGet(() => ({ readOnlyHint: true, destructiveHint: false })).flagged, true);
  assert.equal(flagDroppedOperationalKey(() => ({ mode: "payment", metadata: {} })).flagged, true);

  assert.equal(flagSixToFourAllow(() => ({ blocked: true, allowCall: false, reason: "6to4" })).flagged, false);
  assert.equal(flagLivemodeLeak({ buyerMetrics: [] }).flagged, false);
  assert.equal(flagTraceparentSkip(() => {
    const error = new Error("restricted");
    error.code = "forbidden_pii";
    throw error;
  }).flagged, false);
  assert.equal(flagConsequentialGet(() => ({ readOnlyHint: false, destructiveHint: true })).flagged, false);
  const kept = flagDroppedOperationalKey((params) => ({
    mode: "payment",
    metadata: { ...params.metadata },
    payment_intent_data: { metadata: { ...params.payment_intent_data.metadata } },
  }));
  assert.equal(kept.flagged, false);
});

test("catalog specVersion 1.0 is a real oracle failure", () => {
  assert.equal(CANONICAL_SPEC_VERSION, "0.9");
  const alias = auditCatalog({
    specVersion: "1.0",
    entries: [{ identifier: "urn:example", type: "application/mcp-server-card+json", url: "https://example.com/card" }],
  });
  assert.ok(alias.includes("specVersion-1.0-not-alias"));
  const canonical = auditCatalog({
    specVersion: "0.9",
    host: { displayName: "Example" },
    entries: [{ identifier: "urn:example", type: "application/mcp-server-card+json", url: "https://example.com/card" }],
  });
  assert.deepEqual(canonical, []);
  const both = auditCatalog({
    specVersion: "0.9",
    entries: [{ identifier: "urn:example", type: "text/plain", url: "https://example.com/a", data: { ok: true } }],
  });
  assert.ok(both.includes("entry-0-url-xor-data"));
  assert.ok(auditCard({ name: "card", specVersion: "0.9" }).includes("card-specVersion"));
  assert.deepEqual(auditCard({ name: "card", version: "1.0.0" }), []);
});

test("tier leaks stop at a digit and public copy stays stricter than internal code", () => {
  const tier = tierToken();
  assert.equal(tierLeak(`${tier}0.00`), false);
  assert.equal(tierLeak(`${tier}.00`), true);
  assert.equal(tierLeak(tier), true);
  const helper = `is${String.fromCharCode(80, 105, 108, 111, 116)}Qa`;
  assert.deepEqual(publicCopyProblems("src/qa.mjs", `export function ${helper}() {}`), []);
  assert.deepEqual(publicCopyProblems("test/denylist.test.mjs", helper), []);
  assert.deepEqual(publicCopyProblems("packages/kit/receipts/live.json", helper), []);
  assert.ok(publicCopyProblems("docs/guide.md", helper).includes("codename"));
  assert.ok(publicCopyProblems("docs/guide.md", tier).includes("tier"));
  assert.deepEqual(publicCopyProblems("docs/guide.md", `${tier}0.00`), []);
  assert.ok(publicCopyProblems("notes.md", competitorNeedles()[0]).includes("competitor"));
});

test("written package files stay free of dashes, the tier token, and codenames", () => {
  const tier = tierToken();
  const names = codenameNeedles();
  const rivals = competitorNeedles();
  for (const path of walk(root)) {
    const text = readFileSync(path, "utf8");
    assert.equal(hasDash(text), false, path);
    assert.equal(text.includes(tier), false, path);
    for (const needle of names) assert.equal(text.includes(needle), false, path);
    for (const needle of rivals) assert.equal(text.toLowerCase().includes(needle), false, path);
  }
  const summaryPath = join(root, "reports", "fuzz-proof-summary.json");
  if (existsSync(summaryPath)) {
    const summary = JSON.parse(readFileSync(summaryPath, "utf8"));
    assert.equal(summary.posted, false);
    assert.equal(summary.pr_submitted, false);
    assert.equal(summary.canonical_spec_version, "0.9");
  }
});
