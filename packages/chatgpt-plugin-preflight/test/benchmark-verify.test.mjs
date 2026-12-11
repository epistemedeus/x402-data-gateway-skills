import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { collectRegistryServers, createHarvest } from "../scripts/run-benchmark.mjs";
import { computeFunnel } from "../scripts/verify.mjs";

const root = fileURLToPath(new URL("..", import.meta.url));
const PILOT = String.fromCharCode(80, 105, 108, 111, 116);
const COMPETITORS = [
  String.fromCharCode(104, 121, 114, 111, 115),
  String.fromCharCode(112, 101, 101, 99),
  String.fromCharCode(112, 114, 111, 102, 111, 117, 110, 100),
  String.fromCharCode(112, 111, 115, 116, 104, 111, 103),
];

test("registry hosts collapse to one probe and skip placeholders", () => {
  const harvest = collectRegistryServers([
    { server: { remotes: [
      { type: "streamable-http", url: "https://mcp.example.test/a" },
      { type: "streamable-http", url: "https://mcp.example.test/b" },
    ] } },
    { server: { remotes: [{ type: "streamable-http", url: "https://MCP.example.test/c" }] } },
    { server: { remotes: [{ type: "streamable-http", url: "https://{host}.example.test/mcp" }] } },
    { server: { remotes: [{ type: "sse", url: "http://insecure.example.test/mcp" }] } },
    { server: { packages: [{ transport: { type: "stdio" } }], remotes: [] } },
  ], createHarvest());
  assert.equal(harvest.hosts.size, 1);
  assert.equal(harvest.remotes_collapsed, 2);
  assert.equal(harvest.https_remotes_seen, 3);
  assert.equal(harvest.template_placeholder_skipped, 1);
  assert.equal(harvest.non_https_skipped, 1);
  assert.equal(harvest.command_mcp_definitions_seen, 1);
  assert.equal(JSON.stringify([...harvest.hosts.keys()]).includes("{"), false);
});

test("verify accepts the sealed benchmark and its funnel", () => {
  const stdout = execFileSync(process.execPath, ["scripts/verify.mjs"], { cwd: root, encoding: "utf8" });
  const summary = JSON.parse(stdout);
  assert.equal(summary.ok, true);
  const benchmark = JSON.parse(readFileSync(join(root, "data/dec11-chatgpt-preflight-benchmark.json"), "utf8"));
  const funnel = computeFunnel(benchmark.hosts);
  assert.equal(funnel.harvested, funnel.attempted + funnel.not_attempted);
  assert.equal(funnel.attempted, funnel.checked + funnel.unreachable);
  assert.equal(funnel.unreachable, funnel.ssrf_blocked + funnel.dns_unresolved + funnel.tls_failed + funnel.timeout + funnel.connect_failed + funnel.redirect_rejected);
  assert.ok(funnel.harvested >= 150);
  assert.ok(funnel.attempted >= 100);
  assert.ok(benchmark.wall_clock_ms <= 180000);
  const text = JSON.stringify(benchmark);
  assert.equal(text.includes("https://"), false);
  assert.equal(text.includes("@"), false);
  assert.equal(text.includes(["$", "49"].join("")), false);
  assert.equal(text.includes(PILOT), false);
  for (const name of COMPETITORS) assert.equal(text.toLowerCase().includes(name), false);
});

test("npm pack excludes tests and stays inside the public allowlist", () => {
  const raw = execFileSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, npm_config_loglevel: "error" },
  });
  const start = raw.indexOf("[");
  const parsed = JSON.parse(start === -1 ? raw : raw.slice(start));
  const entry = Array.isArray(parsed) ? parsed[0] : parsed;
  const files = entry.files.map((file) => String(file.path).replace(/^\.?\//, "").replace(/^package\//, ""));
  const exact = new Set([
    "package.json",
    "README.md",
    "LICENSE-MIT",
    "LICENSE-CC0",
    "SHA256SUMS.json",
    "action.yml",
  ]);
  const prefixes = ["bin/", "src/", "schema/", "data/", "scripts/"];
  assert.equal(files.some((file) => file.startsWith("test/")), false);
  for (const rel of ["bin/chatgpt-plugin-preflight.mjs", "src/index.mjs", "data/dec11-chatgpt-preflight-benchmark.json", "schema/benchmark.schema.json"]) {
    assert.equal(files.includes(rel), true, rel);
  }
  for (const rel of files) {
    const allowed = exact.has(rel) || prefixes.some((prefix) => rel.startsWith(prefix));
    assert.equal(allowed, true, rel);
    const text = readFileSync(join(root, rel), "utf8").toLowerCase();
    for (const name of COMPETITORS) assert.equal(text.includes(name), false, rel);
    assert.equal(text.includes(["$", "49"].join("")), false, rel);
  }
});
