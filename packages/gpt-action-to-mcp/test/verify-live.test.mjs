import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import test from "node:test";
import { convertOpenApi, writeBundle } from "../src/convert.mjs";
import { verifyLive } from "../src/verify-live.mjs";

const SPEC = {
  openapi: "3.1.0",
  info: { title: "Demo", version: "1.0.0", description: "No tools here" },
  paths: {},
};

const PAID = `{
  "openapi": "3.1.0",
  "info": { "title": "Pay", "version": "1.0.0" },
  "servers": [{ "url": "https://example.com" }],
  "paths": {
    "/ping": { "get": { "operationId": "ping", "summary": "Ping", "responses": { "200": { "description": "ok" } } } }
  }
}`;

test("fallback tool clears the empty-tool warning and stays read-only", async () => {
  const plain = convertOpenApi(JSON.stringify(SPEC));
  assert.equal(plain.manifest.tools.length, 0);
  assert.equal(plain.manifest.warnings.some((item) => item.code === "zero-tools-skills-only-risk"), true);
  const bundle = convertOpenApi(JSON.stringify(SPEC), { fallbackTool: true });
  assert.equal(bundle.manifest.tools.length, 1);
  const tool = bundle.manifest.tools[0];
  assert.equal(tool.name, "describe_service");
  assert.equal(tool.annotations.readOnlyHint, true);
  assert.equal(tool.annotations.destructiveHint, false);
  assert.equal(bundle.manifest.warnings.some((item) => item.code === "zero-tools-skills-only-risk"), false);
  const dir = mkdtempSync(join(tmpdir(), "gpt-fallback-"));
  try {
    writeBundle(dir, bundle, { target: "node" });
    const result = await verifyLive(dir, { target: "node" });
    assert.equal(result.ok, true, JSON.stringify(result.checks));
    const listed = result.checks.find((item) => item.name === "tools-list");
    assert.equal(listed.ok, true);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("verify-live checks discovery and a bounded 402 challenge", async () => {
  const dir = mkdtempSync(join(tmpdir(), "gpt-live-"));
  const payTo = "0x1111111111111111111111111111111111111111";
  try {
    const bundle = convertOpenApi(PAID, { price: "0.01", mpp: true, mppNetwork: "tempo:1" });
    writeBundle(dir, bundle, { target: "all" });
    const node = await verifyLive(dir, { target: "node", payTo, monetize: "x402" });
    assert.equal(node.ok, true, JSON.stringify(node.checks));
    assert.equal(node.checks.some((item) => item.name === "payment" && item.ok), true);
    const worker = await verifyLive(dir, { target: "cloudflare-worker", payTo, monetize: "mpp" });
    assert.equal(worker.ok, true, JSON.stringify(worker.checks));
    const bin = fileURLToPath(new URL("../bin/gpt-action-to-mcp.mjs", import.meta.url));
    const cli = spawnSync(process.execPath, [bin, "verify-live", dir, "--monetize", "x402"], {
      encoding: "utf8",
      env: { ...process.env, GPT_ACTION_PAY_TO: payTo },
    });
    assert.equal(cli.status, 0, cli.stderr);
    const body = JSON.parse(cli.stdout);
    assert.equal(body.ok, true);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
