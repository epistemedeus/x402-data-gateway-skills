import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { createInterface } from "node:readline";
import { readdir, readFile, stat } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";
import { diagnose } from "../src/diagnose.mjs";
import { keccak256Hex } from "../src/keccak256.mjs";
import { handleMcpMessage, startMcpHttpServer } from "../src/mcp-server.mjs";
import { toSarif } from "../src/sarif.mjs";

const root = dirname(fileURLToPath(import.meta.url));
const pkg = dirname(root);
const bin = join(pkg, "bin", "wire-conformance-doctor.mjs");

function hintsOk(tools) {
  assert.ok(tools.length >= 3);
  for (const tool of tools) {
    assert.equal(typeof tool.annotations.readOnlyHint, "boolean");
    assert.equal(typeof tool.annotations.destructiveHint, "boolean");
    assert.equal(tool.annotations.readOnlyHint, true);
    assert.equal(tool.annotations.destructiveHint, false);
    assert.notEqual(tool.annotations.readOnlyHint, tool.annotations.destructiveHint);
  }
}

test("stdio tools/list returns XOR read-only hints", async () => {
  const child = spawn(process.execPath, [bin, "mcp", "--stdio"], { cwd: pkg, stdio: ["pipe", "pipe", "pipe"] });
  const lines = createInterface({ input: child.stdout });
  const queue = [];
  const waiters = [];
  lines.on("line", (line) => {
    if (waiters.length > 0) waiters.shift()(line);
    else queue.push(line);
  });
  const next = () => (queue.length > 0
    ? Promise.resolve(queue.shift())
    : new Promise((resolve) => waiters.push(resolve)));
  child.stdin.write(`${JSON.stringify({
    jsonrpc: "2.0",
    id: 1,
    method: "initialize",
    params: { protocolVersion: "2025-11-25", capabilities: {}, clientInfo: { name: "test", version: "1.0.0" } },
  })}\n`);
  const init = JSON.parse(await next());
  assert.equal(init.result.serverInfo.name, "wire-conformance-doctor");
  assert.equal(init.result.protocolVersion, "2025-11-25");
  child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} })}\n`);
  const listed = JSON.parse(await next());
  hintsOk(listed.result.tools);
  child.kill();
  await new Promise((resolve) => child.once("close", resolve));
});

test("HTTP MCP server passes its own SEP-2127 and MCP checks", async () => {
  const server = await startMcpHttpServer({ host: "127.0.0.1", port: 0 });
  try {
    const listed = await fetch(server.url, {
      method: "POST",
      headers: { "content-type": "application/json", accept: "application/json, text/event-stream" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} }),
    });
    const body = await listed.json();
    hintsOk(body.result.tools);
    const catalogRes = await fetch(`${server.origin}/.well-known/ai-catalog.json`);
    const catalog = await catalogRes.json();
    assert.equal(catalog.specVersion, "0.9");
    assert.equal(catalog.host.displayName, "Wire Conformance Doctor");
    assert.equal(catalogRes.headers.get("access-control-allow-origin"), "*");
    assert.match(catalogRes.headers.get("content-type"), /charset=utf-8/i);
    assert.match(catalogRes.headers.get("etag"), /^"[0-9a-f]{64}"$/);
    const etag = catalogRes.headers.get("etag");
    const cached = await fetch(`${server.origin}/.well-known/ai-catalog.json`, { headers: { "if-none-match": etag } });
    assert.equal(cached.status, 304);
    const head = await fetch(`${server.origin}/mcp/server-card`, { method: "HEAD" });
    assert.equal(head.status, 200);
    const options = await fetch(`${server.origin}/mcp/server-card`, { method: "OPTIONS" });
    assert.equal(options.status, 204);
    const card = await (await fetch(`${server.origin}/mcp/server-card`)).json();
    assert.equal(Object.hasOwn(card, "specVersion"), false);
    const report = await diagnose(server.url, { protocols: ["mcp"], allowLoopback: true, timeoutMs: 2000 });
    assert.equal(report.verdict, "pass", JSON.stringify(report.protocols));
    assert.deepEqual(report.failureCodes, []);
    const verified = await handleMcpMessage({
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "verify_receipt_hash",
        arguments: { receipt: report.receipt, responseHash: report.responseHash },
      },
    });
    const payload = JSON.parse(verified.result.content[0].text);
    assert.equal(payload.match, true);
    assert.equal(keccak256Hex(report.receiptBytes), report.responseHash);
  } finally {
    await server.close();
  }
});

test("SARIF 2.1.0 carries the failure rule", async () => {
  const server = await startMcpHttpServer({ host: "127.0.0.1", port: 0 });
  try {
    const report = await diagnose(`${server.origin}/`, { protocols: ["a2a"], allowLoopback: true, timeoutMs: 2000 });
    assert.deepEqual(report.failureCodes, ["a2a_invalid_or_missing_card"]);
    const sarif = toSarif(report);
    assert.equal(sarif.version, "2.1.0");
    assert.match(sarif.$schema, /2\.1\.0/);
    assert.equal(sarif.runs.length, 1);
    assert.equal(sarif.runs[0].tool.driver.name, "wire-conformance-doctor");
    assert.equal(sarif.runs[0].results[0].ruleId, "a2a_invalid_or_missing_card");
    assert.equal(sarif.runs[0].results[0].level, "error");
    assert.equal(typeof sarif.runs[0].results[0].message.text, "string");
    assert.equal(sarif.runs[0].tool.driver.rules[0].id, "a2a_invalid_or_missing_card");
  } finally {
    await server.close();
  }
});

test("npm pack allowlist excludes tests and runtime dependencies stay empty", async () => {
  const packed = spawnSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], {
    cwd: pkg,
    encoding: "utf8",
  });
  assert.equal(packed.status, 0, packed.stderr);
  const json = JSON.parse(packed.stdout);
  const entry = Array.isArray(json) ? json[0] : json;
  const paths = entry.files.map((file) => file.path);
  assert.ok(paths.includes("package.json"));
  assert.ok(paths.includes("bin/wire-conformance-doctor.mjs"));
  assert.ok(paths.includes("src/index.mjs"));
  assert.equal(paths.some((file) => file === "test" || file.startsWith("test/")), false);
  const pkgJson = JSON.parse(await readFile(join(pkg, "package.json"), "utf8"));
  assert.equal(pkgJson.dependencies, undefined);
  assert.equal(pkgJson.devDependencies, undefined);
  assert.equal(pkgJson.license, "MIT");
});

test("public package text avoids blocked marks", async () => {
  async function walk(dir) {
    const out = [];
    for (const name of await readdir(dir)) {
      if (name === "node_modules" || name === "test") continue;
      const path = join(dir, name);
      const info = await stat(path);
      if (info.isDirectory()) out.push(...await walk(path));
      else out.push(path);
    }
    return out;
  }
  const banned = ["\u2014", "\u2013", `$${49}`, "OpenClaw", "Pilot", "Claude", "ChatGPT", "Anthropic"];
  for (const file of await walk(pkg)) {
    const text = await readFile(file, "utf8");
    for (const mark of banned) assert.equal(text.includes(mark), false, `${file} contains ${mark}`);
  }
});
