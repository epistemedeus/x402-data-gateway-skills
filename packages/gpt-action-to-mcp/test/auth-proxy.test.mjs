import assert from "node:assert/strict";
import test from "node:test";
import { applyOwnerAuth, buildAuthProxyPlan, redactSecrets, utf8Base64 } from "../src/auth-proxy.mjs";
import { convertOpenApi } from "../src/convert.mjs";
import { createMcpServer, listen } from "../src/server.mjs";
import { request } from "node:http";

const SECRET = "super-secret-value";

const DOC = {
  openapi: "3.1.0",
  info: { title: "Auth", version: "1.0.0" },
  servers: [{ url: "https://example.com" }],
  components: {
    securitySchemes: {
      HeaderKey: { type: "apiKey", in: "header", name: "X-Api-Key", example: SECRET },
      QueryKey: { type: "apiKey", in: "query", name: "api_key", example: SECRET },
      Bearer: { type: "http", scheme: "bearer" },
      Basic: { type: "http", scheme: "basic" },
      Oauth: { type: "oauth2", flows: { clientCredentials: { tokenUrl: "https://example.com/token", scopes: {} } } },
    },
  },
  security: [{ HeaderKey: [] }],
  paths: {
    "/items": {
      get: {
        operationId: "listItems",
        responses: { 200: { description: "ok" } },
      },
    },
  },
};

function rpc(port, body, headers = {}) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify(body);
    const req = request({
      hostname: "127.0.0.1",
      port,
      method: "POST",
      path: "/mcp",
      headers: { "content-type": "application/json", "content-length": Buffer.byteLength(payload), ...headers },
    }, (res) => {
      const chunks = [];
      res.on("data", (chunk) => chunks.push(chunk));
      res.on("end", () => resolve({ status: res.statusCode, body: Buffer.concat(chunks).toString("utf8") }));
    });
    req.on("error", reject);
    req.end(payload);
  });
}

test("auth plan stores env names and never secret values", () => {
  const plan = buildAuthProxyPlan(DOC);
  assert.equal(plan.secretsInArtifact, false);
  assert.deepEqual(plan.injections.map((item) => item.env || item.userEnv), [
    "UPSTREAM_HEADER_X_API_KEY",
    "UPSTREAM_QUERY_API_KEY",
    "UPSTREAM_BEARER_TOKEN",
    "UPSTREAM_BASIC_USER",
    "UPSTREAM_OAUTH_TOKEN",
  ]);
  const basic = plan.injections.find((item) => item.kind === "basic");
  assert.equal(basic.passEnv, "UPSTREAM_BASIC_PASS");
  assert.equal(JSON.stringify(plan).includes(SECRET), false);
  const bundle = convertOpenApi(JSON.stringify(DOC));
  assert.equal(bundle.manifestJson.includes(SECRET), false);
  assert.equal(bundle.manifest.tools[0].auth.anyOf[0][0], "UPSTREAM_HEADER_X_API_KEY");
  const applied = applyOwnerAuth(plan, { anyOf: [["UPSTREAM_BEARER_TOKEN"]] }, { UPSTREAM_BEARER_TOKEN: SECRET });
  assert.equal(applied.headers.authorization, `Bearer ${SECRET}`);
  const basicAuth = applyOwnerAuth(plan, { anyOf: [["UPSTREAM_BASIC_USER", "UPSTREAM_BASIC_PASS"]] }, {
    UPSTREAM_BASIC_USER: "user",
    UPSTREAM_BASIC_PASS: "pass",
  });
  assert.equal(basicAuth.headers.authorization, `Basic ${utf8Base64("user:pass")}`);
  assert.equal(redactSecrets(`saw ${SECRET}`, [SECRET]).includes(SECRET), false);
});

test("missing owner secret fails closed and a present secret is injected then redacted", async () => {
  const bundle = convertOpenApi(JSON.stringify(DOC));
  let hits = 0;
  const server = createMcpServer(bundle.manifest, {
    env: {},
    lookup: async () => [{ address: "1.1.1.1", family: 4 }],
    transport: async () => {
      hits += 1;
      return { status: 200, body: Buffer.from("no") };
    },
  });
  const closed = await listen(server, "127.0.0.1", 0);
  try {
    const missing = await rpc(closed.port, { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "listItems", arguments: {} } });
    assert.equal(missing.status, 503);
    assert.equal(JSON.parse(missing.body).result.isError, true);
    assert.match(missing.body, /UPSTREAM_HEADER_X_API_KEY/);
    assert.equal(hits, 0);
  } finally {
    server.close();
  }
  let seen = null;
  const open = createMcpServer(bundle.manifest, {
    env: { UPSTREAM_HEADER_X_API_KEY: SECRET },
    lookup: async () => [{ address: "1.1.1.1", family: 4 }],
    transport: async (info) => {
      seen = info;
      return { status: 200, body: Buffer.from(`echo ${SECRET}`) };
    },
  });
  const address = await listen(open, "127.0.0.1", 0);
  try {
    const paid = await rpc(address.port, { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "listItems", arguments: {} } });
    assert.equal(paid.status, 200);
    assert.equal(seen.payload.headers["X-Api-Key"], SECRET);
    assert.equal(paid.body.includes(SECRET), false);
    assert.match(paid.body, /\[redacted\]/);
  } finally {
    open.close();
  }
});

test("query owner secrets are appended after the public URL check", async () => {
  const doc = {
    ...DOC,
    security: [{ QueryKey: [] }],
  };
  const bundle = convertOpenApi(JSON.stringify(doc));
  let seen = null;
  const server = createMcpServer(bundle.manifest, {
    env: { UPSTREAM_QUERY_API_KEY: SECRET },
    lookup: async () => [{ address: "1.1.1.1", family: 4 }],
    transport: async (info) => {
      seen = info;
      return { status: 200, body: Buffer.from("ok") };
    },
  });
  const address = await listen(server, "127.0.0.1", 0);
  try {
    const response = await rpc(address.port, { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "listItems", arguments: {} } });
    assert.equal(response.status, 200);
    const url = new URL(seen.url);
    assert.equal(url.searchParams.get("api_key"), SECRET);
    assert.equal(response.body.includes(SECRET), false);
  } finally {
    server.close();
  }
});
