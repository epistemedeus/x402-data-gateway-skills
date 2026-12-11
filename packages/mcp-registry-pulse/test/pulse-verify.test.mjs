import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { FORBIDDEN_KEYS, assertPulseClean } from "../src/anonymize.mjs";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));

test("rejects the 17 forbidden keys and NFKC sensitive strings", () => {
  assert.equal(FORBIDDEN_KEYS.length, 17);
  assert.throws(() => assertPulseClean({ userId: "abc" }), /forbidden_key/);
  assert.throws(() => assertPulseClean({ note: "user\uFF20example.test" }), /forbidden_at_value/);
  assert.throws(() => assertPulseClean({ note: `0x${"ab".repeat(20)}` }), /forbidden_hex_prefix/);
  assert.throws(() => assertPulseClean({ note: "ab".repeat(20) }), /forbidden_wallet_value/);
  assert.throws(() => assertPulseClean({ note: "https://example.test/a" }), /forbidden_url_value/);
  assert.throws(() => assertPulseClean({ note: "10.1.2.3" }), /forbidden_ip_value/);
  assert.throws(() => assertPulseClean({ note: "example.test" }), /forbidden_hostname_value/);
  assert.doesNotThrow(() => assertPulseClean({ host_hash: "ab".repeat(32), outcome: "checked" }));
});

test("verify.mjs accepts the sealed pulse and the funnel identities hold", async () => {
  const run = spawnSync(process.execPath, ["scripts/verify.mjs"], { cwd: ROOT, encoding: "utf8" });
  assert.equal(run.status, 0, run.stderr);
  const summary = JSON.parse(run.stdout);
  assert.equal(summary.ok, true);
  assert.ok(summary.attempted >= 250);
  assert.ok(summary.wall_clock_ms <= 240000);
  assert.ok(summary.a2a_newest_attempted >= 20);

  const pulse = JSON.parse(await readFile(join(ROOT, "data", "dec11-mcp-registry-pulse.json"), "utf8"));
  assertPulseClean(pulse);
  const funnel = pulse.funnel;
  assert.equal(funnel.distinct_https_hosts, funnel.attempted + funnel.not_attempted);
  assert.equal(funnel.attempted, funnel.checked + funnel.unreachable);
  assert.equal(
    funnel.unreachable,
    funnel.ssrf_blocked + funnel.dns_unresolved + funnel.tls_failed + funnel.timeout + funnel.connect_failed,
  );
  assert.equal(funnel.https_remotes, funnel.distinct_https_hosts + funnel.remotes_collapsed);
  assert.equal(funnel.probes_per_origin, 1);
  assert.equal(pulse.hosts.length, funnel.distinct_https_hosts);
  assert.equal(
    pulse.adoption.ai_catalog_json_found,
    pulse.adoption.ai_catalog_spec_0_9 + pulse.adoption.ai_catalog_spec_1_0 + pulse.adoption.ai_catalog_spec_other,
  );
  const text = await readFile(join(ROOT, "data", "dec11-mcp-registry-pulse.json"), "utf8");
  assert.equal(text.includes("\u2014"), false);
  assert.equal(text.includes("\u2013"), false);
  assert.equal(text.includes("$" + "49"), false);
});

test("npm pack dry run omits the test directory", () => {
  const run = spawnSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], { cwd: ROOT, encoding: "utf8" });
  assert.equal(run.status, 0, run.stderr);
  const start = run.stdout.indexOf("[");
  const packed = JSON.parse(run.stdout.slice(start));
  const files = packed[0].files.map((file) => file.path);
  assert.equal(files.some((file) => file.includes("/test/") || file.startsWith("test/")), false);
  assert.ok(files.some((file) => file.endsWith("src/index.mjs")));
  assert.ok(files.some((file) => file.endsWith("bin/mcp-registry-pulse.mjs")));
  assert.ok(files.some((file) => file.endsWith("data/dec11-mcp-registry-pulse.json")));
  const manifest = JSON.parse(run.stdout.slice(start))[0];
  assert.equal(manifest.name, "@neomorphic/mcp-registry-pulse");
});
