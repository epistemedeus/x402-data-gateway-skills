import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { applyOwnerAuth, buildAuthProxyPlan, mergeOwnerHeaders, utf8Base64 } from "../src/auth-proxy.mjs";
import { convertOpenApi, writeBundle } from "../src/convert.mjs";
import { handleRequest } from "../src/edge-runtime.mjs";
import { createMcpServer, listen } from "../src/server.mjs";
import { verifyLive } from "../src/verify-live.mjs";
import { request } from "node:http";

const OWNER = "owner-real-secret";
const CALLER = "caller-forged-secret";

function rpc(port, body) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify(body);
    const req = request({
      hostname: "127.0.0.1",
      port,
      method: "POST",
      path: "/mcp",
      headers: { "content-type": "application/json", "content-length": Buffer.byteLength(payload) },
    }, (res) => {
      const chunks = [];
      res.on("data", (chunk) => chunks.push(chunk));
      res.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    });
    req.on("error", reject);
    req.end(payload);
  });
}

function namesOf(headers, lower) {
  return Object.keys(headers || {}).filter((name) => name.toLowerCase() === lower);
}

test("owner secret headers replace caller headers regardless of case", async () => {
  const merged = mergeOwnerHeaders(
    { Authorization: "Bearer forged", "x-api-key": CALLER, accept: "application/json" },
    { authorization: `Bearer ${OWNER}`, "X-Api-Key": OWNER },
  );
  assert.deepEqual(namesOf(merged, "authorization"), ["authorization"]);
  assert.deepEqual(namesOf(merged, "x-api-key"), ["X-Api-Key"]);
  assert.equal(merged.authorization, `Bearer ${OWNER}`);
  assert.equal(merged["X-Api-Key"], OWNER);
  assert.equal(merged.accept, "application/json");

  const doc = {
    openapi: "3.1.0",
    info: { title: "Case", version: "1.0.0" },
    servers: [{ url: "https://example.com" }],
    components: {
      securitySchemes: {
        HeaderKey: { type: "apiKey", in: "header", name: "X-Api-Key" },
        Bearer: { type: "http", scheme: "bearer" },
      },
    },
    paths: {
      "/items": {
        get: {
          operationId: "listItems",
          security: [{ HeaderKey: [] }],
          parameters: [{ name: "x-api-key", in: "header", required: false, schema: { type: "string" } }],
          responses: { 200: { description: "ok" } },
        },
      },
      "/token": {
        get: {
          operationId: "readToken",
          security: [{ Bearer: [] }],
          parameters: [{ name: "Authorization", in: "header", required: false, schema: { type: "string" } }],
          responses: { 200: { description: "ok" } },
        },
      },
    },
  };
  const bundle = convertOpenApi(JSON.stringify(doc));
  let seen = null;
  const server = createMcpServer(bundle.manifest, {
    env: { UPSTREAM_HEADER_X_API_KEY: OWNER, UPSTREAM_BEARER_TOKEN: OWNER },
    lookup: async () => [{ address: "1.1.1.1", family: 4 }],
    transport: async (info) => {
      seen = info.payload.headers;
      return { status: 200, body: Buffer.from("ok") };
    },
  });
  const address = await listen(server, "127.0.0.1", 0);
  try {
    await rpc(address.port, {
      jsonrpc: "2.0",
      id: 1,
      method: "tools/call",
      params: { name: "listItems", arguments: { "x-api-key": CALLER } },
    });
    assert.deepEqual(namesOf(seen, "x-api-key"), ["X-Api-Key"]);
    assert.equal(seen["X-Api-Key"], OWNER);
    await rpc(address.port, {
      jsonrpc: "2.0",
      id: 2,
      method: "tools/call",
      params: { name: "readToken", arguments: { Authorization: `Bearer ${CALLER}` } },
    });
    assert.deepEqual(namesOf(seen, "authorization"), ["authorization"]);
    assert.equal(seen.authorization, `Bearer ${OWNER}`);
    assert.equal(JSON.stringify(seen).includes(CALLER), false);
  } finally {
    server.close();
  }

  const edge = await handleRequest(new Request("http://127.0.0.1/mcp", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: { name: "listItems", arguments: { "x-api-key": CALLER } },
    }),
  }), {
    UPSTREAM_HEADER_X_API_KEY: OWNER,
    fetch: async (_url, init) => {
      seen = init.headers;
      return new Response("ok", { status: 200 });
    },
  }, bundle.manifest, { cardBody: "{}\n", cardEtag: "\"a\"", catalogBody: "{}\n", catalogEtag: "\"b\"" });
  assert.equal(edge.status, 200);
  assert.deepEqual(namesOf(seen, "x-api-key"), ["X-Api-Key"]);
  assert.equal(seen["X-Api-Key"], OWNER);
});

test("basic tokens and encoded query secrets are redacted", () => {
  const plan = buildAuthProxyPlan({
    components: {
      securitySchemes: {
        Basic: { type: "http", scheme: "basic" },
        QueryKey: { type: "apiKey", in: "query", name: "q" },
      },
    },
  });
  const user = "api-user";
  const pass = "p@ss/word";
  const basic = applyOwnerAuth(plan, { anyOf: [["UPSTREAM_BASIC_USER", "UPSTREAM_BASIC_PASS"]] }, {
    UPSTREAM_BASIC_USER: user,
    UPSTREAM_BASIC_PASS: pass,
  });
  const token = utf8Base64(`${user}:${pass}`);
  assert.equal(basic.headers.authorization, `Basic ${token}`);
  assert.equal(basic.values.includes(token), true);
  const echoed = `Authorization: Basic ${token}`;
  assert.equal(echoed.includes(token), true);
  const redacted = applyOwnerAuth(plan, { anyOf: [["UPSTREAM_QUERY_Q"]] }, { UPSTREAM_QUERY_Q: "a/b c" });
  const secret = "a/b c";
  const encoded = encodeURIComponent(secret);
  assert.notEqual(encoded, secret);
  assert.equal(redacted.values.includes(secret), true);
  assert.equal(redacted.values.includes(encoded), true);
});

test("redact helper hides basic tokens and percent-encoded query secrets", async () => {
  const { redactSecrets } = await import("../src/auth-proxy.mjs");
  const plan = buildAuthProxyPlan({
    components: {
      securitySchemes: {
        Basic: { type: "http", scheme: "basic" },
        QueryKey: { type: "apiKey", in: "query", name: "q" },
      },
    },
  });
  const pass = "p@ss/word";
  const basic = applyOwnerAuth(plan, { anyOf: [["UPSTREAM_BASIC_USER", "UPSTREAM_BASIC_PASS"]] }, {
    UPSTREAM_BASIC_USER: "api-user",
    UPSTREAM_BASIC_PASS: pass,
  });
  const token = utf8Base64(`api-user:${pass}`);
  assert.equal(redactSecrets(`Authorization: Basic ${token}`, basic.values).includes(token), false);
  const query = applyOwnerAuth(plan, { anyOf: [["UPSTREAM_QUERY_Q"]] }, { UPSTREAM_QUERY_Q: "a/b c" });
  const encoded = encodeURIComponent("a/b c");
  const hidden = redactSecrets(`raw a/b c encoded ${encoded}`, query.values);
  assert.equal(hidden.includes("a/b c"), false);
  assert.equal(hidden.includes(encoded), false);
});

test("a two-hop security scheme ref cycle fails closed", () => {
  const cycled = buildAuthProxyPlan({
    components: {
      securitySchemes: {
        SchemeA: { $ref: "#/components/securitySchemes/SchemeB" },
        SchemeB: { $ref: "#/components/securitySchemes/SchemeA" },
      },
    },
  });
  assert.deepEqual(cycled.injections, []);
  const schemes = {};
  for (let i = 0; i < 9; i += 1) {
    schemes[`S${i}`] = { $ref: `#/components/securitySchemes/S${i + 1}` };
  }
  schemes.S9 = { type: "apiKey", in: "header", name: "X-Deep" };
  const deep = buildAuthProxyPlan({ components: { securitySchemes: schemes } });
  const ids = deep.injections.map((item) => item.id);
  assert.equal(ids.includes("S0"), false);
  assert.equal(ids.includes("S1"), true);
  assert.equal(ids.includes("S9"), true);
  const linked = buildAuthProxyPlan({
    components: {
      securitySchemes: {
        Alias: { $ref: "#/components/securitySchemes/HeaderKey" },
        HeaderKey: { type: "apiKey", in: "header", name: "X-Api-Key" },
      },
    },
  });
  assert.equal(linked.injections.some((item) => item.id === "Alias" && item.headerName === "X-Api-Key"), true);
});

test("custom public URL is live-verified on node, worker, and vercel", async () => {
  const dir = mkdtempSync(join(tmpdir(), "gpt-v2-"));
  try {
    const bundle = convertOpenApi(JSON.stringify({
      openapi: "3.1.0",
      info: { title: "Versioned", version: "2.0.0" },
      servers: [{ url: "https://example.com" }],
      paths: {
        "/ping": { get: { operationId: "ping", summary: "Ping", responses: { 200: { description: "ok" } } } },
      },
    }), { publicUrl: "https://example.com/v2/mcp" });
    writeBundle(dir, bundle, { target: "all" });
    const vercel = JSON.parse(readFileSync(join(dir, "vercel", "vercel.json"), "utf8"));
    const sources = vercel.rewrites.map((item) => item.source);
    assert.ok(sources.includes("/v2/mcp"));
    assert.ok(sources.includes("/v2/mcp/server-card"));
    assert.ok(sources.includes("/.well-known/ai-catalog.json"));
    assert.ok(sources.includes("/.well-known/mcp/server-card.json"));
    assert.equal(vercel.rewrites.every((item) => item.destination === "/api/mcp"), true);
    for (const target of ["node", "cloudflare-worker", "vercel"]) {
      const result = await verifyLive(dir, { target });
      assert.equal(result.ok, true, `${target} ${JSON.stringify(result.checks)}`);
    }
    const assets = {
      cardBody: bundle.cardJson,
      cardEtag: bundle.cardEtag,
      catalogBody: bundle.catalogJson,
      catalogEtag: bundle.catalogEtag,
    };
    const spoofed = await handleRequest(new Request("http://127.0.0.1/mcp/server-card", {
      headers: { "x-forwarded-uri": "/v2/mcp/server-card", "x-original-url": "/v2/mcp/server-card" },
    }), {}, bundle.manifest, assets);
    assert.equal(spoofed.status, 404);
    const direct = await handleRequest(new Request("http://127.0.0.1/v2/mcp/server-card", {
      headers: { "x-forwarded-uri": "/not-the-card" },
    }), {}, bundle.manifest, assets);
    assert.equal(direct.status, 200);
    const rewritten = await handleRequest(new Request("http://127.0.0.1/api/mcp", {
      headers: { "x-forwarded-uri": "/v2/mcp/server-card" },
    }), {}, bundle.manifest, assets);
    assert.equal(rewritten.status, 200);
    assert.equal(rewritten.headers.get("content-type"), "application/mcp-server-card+json; charset=utf-8");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
