import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { convertOpenApi, writeBundle } from "../src/convert.mjs";
import { handleRequest } from "../src/edge-runtime.mjs";
import { buildChallenge } from "../src/payment.mjs";
import { buildEdgeChallenge } from "../src/challenge-pure.mjs";
import { verifyLive } from "../src/verify-live.mjs";

const SECRET = "owner-secret-value";
const PAY_TO = "0x1111111111111111111111111111111111111111";

const DOC = {
  openapi: "3.1.0",
  info: { title: "Demo", version: "1.2.3" },
  servers: [{ url: "https://example.com" }],
  components: {
    securitySchemes: {
      HeaderKey: { type: "apiKey", in: "header", name: "X-Api-Key" },
    },
  },
  security: [{ HeaderKey: [] }],
  paths: {
    "/items": {
      get: { operationId: "listItems", summary: "List items", responses: { 200: { description: "ok" } } },
    },
  },
};

test("edge runtime refuses 6to4 and allows public nat64 only through fetch", async () => {
  const manifest = {
    publicUrl: "https://example.com/mcp",
    serverCardUrl: "https://example.com/mcp/server-card",
    name: "io.neomorphic/gpt-action",
    version: "1.0.0",
    payment: null,
    authProxyPlan: { secretsInArtifact: false, injections: [] },
    tools: [
      {
        name: "blocked",
        title: "Blocked",
        description: "Blocked",
        method: "get",
        path: "/",
        origin: "https://[2002:808:808::]/",
        parameters: [],
        inputSchema: { type: "object", properties: {} },
        annotations: { title: "Blocked", readOnlyHint: true, destructiveHint: false },
        auth: { anyOf: [] },
      },
      {
        name: "nat",
        title: "Nat",
        description: "Nat",
        method: "get",
        path: "/",
        origin: "https://[64:ff9b::8.8.8.8]/",
        parameters: [],
        inputSchema: { type: "object", properties: {} },
        annotations: { title: "Nat", readOnlyHint: true, destructiveHint: false },
        auth: { anyOf: [] },
      },
    ],
  };
  const assets = { cardBody: "{}\n", cardEtag: "\"abc\"", catalogBody: "{}\n", catalogEtag: "\"def\"" };
  let called = 0;
  const env = {
    fetch: async () => {
      called += 1;
      return new Response("ok", { status: 200 });
    },
  };
  const send = (name) => handleRequest(new Request("http://127.0.0.1/mcp", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name, arguments: {} } }),
  }), env, manifest, assets);
  const blocked = await send("blocked");
  const blockedText = await blocked.text();
  assert.match(blockedText, /6to4/);
  assert.equal(blockedText.includes("2002"), false);
  assert.equal(called, 0);
  const allowed = await send("nat");
  assert.equal((await allowed.text()).includes("ok"), true);
  assert.equal(called, 1);
});

test("edge challenge bytes match the node challenge", () => {
  const input = {
    amount: "0.01",
    payTo: PAY_TO,
    publicUrl: "https://example.com/mcp",
    toolName: "listItems",
    description: "List items",
    mpp: true,
    mppNetwork: "tempo:1",
  };
  const node = buildChallenge(input);
  const edge = buildEdgeChallenge(input);
  assert.equal(edge.header, node.header);
  assert.equal(edge.lineBytes, node.lineBytes);
});

test("emitted worker, vercel handler, and node server proxy the owner secret", async () => {
  const dir = mkdtempSync(join(tmpdir(), "gpt-target-"));
  try {
    const bundle = convertOpenApi(JSON.stringify(DOC));
    writeBundle(dir, bundle, { target: "all" });
    const worker = readFileSync(join(dir, "cloudflare", "worker.mjs"), "utf8");
    const wrangler = readFileSync(join(dir, "cloudflare", "wrangler.toml"), "utf8");
    const deploy = readFileSync(join(dir, "cloudflare", "DEPLOY.md"), "utf8");
    const vercel = readFileSync(join(dir, "vercel", "vercel.json"), "utf8");
    assert.equal(worker.includes("node:"), false);
    assert.equal(worker.includes(SECRET), false);
    assert.match(wrangler, /compatibility_date = "2026-12-01"/);
    assert.match(wrangler, /wrangler secret put UPSTREAM_HEADER_X_API_KEY/);
    assert.equal(wrangler.includes(SECRET), false);
    assert.match(deploy, /wrangler secret put UPSTREAM_HEADER_X_API_KEY/);
    assert.match(vercel, /\/mcp\/server-card/);
    assert.match(vercel, /\/\.well-known\/ai-catalog\.json/);
    assert.match(vercel, /\/\.well-known\/mcp\/server-card\.json/);
    const probe = {
      tool: "listItems",
      secret: SECRET,
      env: { UPSTREAM_HEADER_X_API_KEY: SECRET },
    };
    for (const target of ["node", "cloudflare-worker", "vercel"]) {
      const result = await verifyLive(dir, { target, secretProbe: probe });
      assert.equal(result.ok, true, `${target} ${JSON.stringify(result.checks)}`);
    }
    const blocked = await import(`${(await import("node:url")).pathToFileURL(join(dir, "cloudflare", "worker.mjs")).href}`);
    let called = 0;
    const response = await blocked.default.fetch(new Request("http://127.0.0.1/mcp", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "listItems", arguments: {} } }),
    }), {
      fetch: async () => {
        called += 1;
        return new Response("no", { status: 200 });
      },
    });
    assert.equal(response.status, 503);
    assert.equal(called, 0);
    const text = await response.text();
    assert.match(text, /UPSTREAM_HEADER_X_API_KEY/);
    assert.equal(text.includes(SECRET), false);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
