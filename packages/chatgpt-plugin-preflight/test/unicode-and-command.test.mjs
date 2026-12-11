import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { AnonymizeError, FORBIDDEN_PII_KEYS, assertAnonymized, assertNoForbiddenPii } from "../src/anonymize.mjs";
import { detectCommandMcp } from "../src/command-mcp-detect.mjs";
import { checkManifest, fixManifest } from "../src/index.mjs";
import { readAiCatalog, readServerCard } from "../src/scanner-preflight.mjs";
import { formatCodePoint, inspectString } from "../src/unicode-hygiene.mjs";

const root = new URL("..", import.meta.url);
const bin = new URL("../bin/chatgpt-plugin-preflight.mjs", import.meta.url);

test("bidi, isolates, BOM, zero-width, and C0 controls are removed surgically", () => {
  const points = [];
  for (let cp = 0x202a; cp <= 0x202e; cp += 1) points.push(cp);
  for (let cp = 0x2066; cp <= 0x2069; cp += 1) points.push(cp);
  points.push(0xfeff, 0x200b, 0x200c, 0x200d, 0x200e, 0x200f, 0x061c, 0x0001, 0x007f, 0x0085);
  const dirty = `A${points.map((cp) => String.fromCodePoint(cp)).join("")}B`;
  const inspected = inspectString(dirty);
  assert.equal(inspected.clean, "AB");
  assert.deepEqual(inspected.codepoints, points.map(formatCodePoint));
  const report = checkManifest({ author: { display_name: `Ada${String.fromCodePoint(0x202a)}Lovelace` } });
  assert.equal(report.sanitized_manifest.author.display_name, "AdaLovelace");
  assert.equal(report.findings[0].path, "$.author.display_name");
  assert.deepEqual(report.findings[0].codepoints, ["U+202A"]);
  assert.equal(report.findings[0].code, "chatgpt_bidi_or_control_char");
  const fixed = fixManifest({ author: { display_name: `caf\u00e9${String.fromCodePoint(0xfeff)}` } });
  assert.equal(fixed.manifest.author.display_name, "caf\u00e9");
  assert.deepEqual(fixed.removals[0].codepoints, ["U+FEFF"]);
});

test("fix --write rewrites the manifest and reports code points", () => {
  const dir = mkdtempSync(join(tmpdir(), "preflight-"));
  const file = join(dir, "manifest.json");
  writeFileSync(file, `${JSON.stringify({ author: { display_name: `Ada${String.fromCodePoint(0x202b)}Lovelace` } })}\n`);
  const result = spawnSync(process.execPath, [fileURL(bin), "fix", file, "--write"], { encoding: "utf8" });
  assert.equal(result.status, 0, result.stderr);
  const written = JSON.parse(readFileSync(file, "utf8"));
  assert.equal(written.author.display_name, "AdaLovelace");
  const stdout = JSON.parse(result.stdout);
  assert.equal(stdout.changed, true);
  assert.deepEqual(stdout.removals[0].codepoints, ["U+202B"]);
});

test("stdio, npx, uvx, docker, and node launchers produce a remote scaffold", () => {
  const cases = [
    { mcpServers: { local: { command: "npx", args: ["-y", "sample-pkg"] } }, launcher: "npx" },
    { servers: { local: { type: "stdio", command: "uvx", args: ["sample-pkg"] } }, launcher: "uvx" },
    { command: "docker", args: ["run", "-i", "sample-image"], launcher: "docker" },
    { transport: "stdio", command: "node", args: ["server.js"], launcher: "node" },
  ];
  for (const sample of cases) {
    const { launcher, ...manifest } = sample;
    const found = detectCommandMcp(manifest, { now: "2026-12-11T00:00:00.000Z" });
    assert.equal(found.length, 1, launcher);
    assert.equal(found[0].launcher, launcher);
    const scaffold = found[0].scaffold;
    assert.equal(scaffold.ai_catalog.specVersion, "0.9");
    assert.equal(Object.hasOwn(scaffold.server_card, "specVersion"), false);
    assert.equal(readAiCatalog(scaffold.ai_catalog).accepted, true);
    assert.equal(readServerCard(scaffold.server_card).accepted, true);
    for (const key of ["node22", "cloudflare_worker", "vercel"]) {
      assert.equal(scaffold.templates[key].includes("\u2014"), false);
      assert.equal(scaffold.templates[key].length > 40, true);
    }
    const dir = mkdtempSync(join(tmpdir(), "scaffold-"));
    for (const [name, source] of Object.entries({
      "bridge.mjs": scaffold.templates.node22,
      "worker.mjs": scaffold.templates.cloudflare_worker,
      "route.mjs": scaffold.templates.vercel,
    })) {
      const file = join(dir, name);
      writeFileSync(file, source);
      const checked = spawnSync(process.execPath, ["--check", file], { encoding: "utf8" });
      assert.equal(checked.status, 0, `${launcher} ${name} ${checked.stderr}`);
    }
  }
  assert.equal(detectCommandMcp({
    remotes: [{ type: "streamable-http", url: "https://REMOTE_HOST/mcp" }],
    tools: [{ name: "search", description: "Run a command", inputSchema: { properties: { command: { type: "string" } } } }],
  }).length, 0);
});

test("forbidden keys and NFKC leaks fail closed", () => {
  assert.equal(FORBIDDEN_PII_KEYS.length, 17);
  for (const key of FORBIDDEN_PII_KEYS) {
    assert.throws(() => assertNoForbiddenPii({ [key]: "x" }), (error) => error.code === "forbidden_pii");
    assert.throws(() => assertNoForbiddenPii({ nested: [{ [key.toUpperCase()]: "x" }] }), (error) => error.code === "forbidden_pii");
  }
  assert.throws(() => assertNoForbiddenPii({ "user-agent": "raw" }), (error) => error instanceof AnonymizeError);
  assert.throws(() => assertAnonymized({ note: `ada${String.fromCharCode(0xff20)}example.test` }), (error) => error.code === "pii_leak");
  assert.throws(() => assertAnonymized({ note: "10.1.2.3" }), (error) => error.code === "pii_leak");
  assert.throws(() => assertAnonymized({ note: `0x${"ab".repeat(20)}` }), (error) => error.code === "pii_leak");
  assert.throws(() => assertAnonymized({ note: "https://REMOTE_HOST/mcp" }), (error) => error.code === "pii_leak");
  assert.equal(assertAnonymized({ note: "0.9", hash: "a".repeat(64) }), undefined);
});

function fileURL(url) {
  return new URL(url).pathname;
}
