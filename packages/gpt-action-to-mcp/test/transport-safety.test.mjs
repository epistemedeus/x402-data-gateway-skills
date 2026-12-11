import assert from "node:assert/strict";
import { request } from "node:http";
import test from "node:test";
import { convertOpenApi } from "../src/convert.mjs";
import { handleRequest } from "../src/edge-runtime.mjs";
import { createMcpServer, listen } from "../src/server.mjs";

const SPEC = {
  openapi: "3.1.0",
  info: { title: "Records", version: "1.0.0" },
  servers: [{ url: "https://example.com" }],
  paths: {
    "/records": {
      get: {
        operationId: "listByGet",
        summary: "list records",
        responses: { 200: { description: "ok" } },
      },
      post: {
        operationId: "listRecords",
        summary: "list records",
        responses: { 200: { description: "ok" } },
      },
      put: {
        operationId: "putRecords",
        summary: "list records",
        responses: { 200: { description: "ok" } },
      },
    },
    "/search": {
      post: {
        operationId: "searchRecords",
        summary: "list records",
        "x-openai-isConsequential": false,
        responses: { 200: { description: "ok" } },
      },
    },
  },
};

function httpCall(port, method, path) {
  return new Promise((resolve, reject) => {
    const req = request({ hostname: "127.0.0.1", port, method, path }, (res) => {
      const chunks = [];
      res.on("data", (chunk) => chunks.push(chunk));
      res.on("end", () => {
        resolve({
          status: res.statusCode,
          headers: res.headers,
          body: Buffer.concat(chunks).toString("utf8"),
        });
      });
    });
    req.on("error", reject);
    req.end();
  });
}

test("a write method named like a read stays non-read-only", () => {
  const tools = Object.fromEntries(convertOpenApi(JSON.stringify(SPEC)).manifest.tools.map((tool) => [tool.name, tool]));
  assert.equal(tools.listRecords.annotations.readOnlyHint, false);
  assert.equal(tools.listRecords.annotations.destructiveHint, true);
  assert.equal(tools.putRecords.annotations.readOnlyHint, false);
  assert.equal(tools.putRecords.annotations.destructiveHint, true);
  assert.equal(tools.listByGet.annotations.readOnlyHint, true);
  assert.equal(tools.listByGet.annotations.destructiveHint, false);
  assert.equal(tools.searchRecords.annotations.readOnlyHint, true);
  assert.equal(tools.searchRecords.annotations.destructiveHint, false);
  for (const tool of Object.values(tools)) {
    assert.equal(tool.annotations.readOnlyHint === true, tool.annotations.destructiveHint === false);
  }
});

test("HEAD discovery responses are empty and declare utf-8", async () => {
  const bundle = convertOpenApi(JSON.stringify(SPEC));
  const server = createMcpServer(bundle.manifest, { legacyCard: true });
  const address = await listen(server, "127.0.0.1", 0);
  try {
    const card = await httpCall(address.port, "HEAD", "/mcp/server-card");
    const catalog = await httpCall(address.port, "HEAD", "/.well-known/ai-catalog.json");
    const legacy = await httpCall(address.port, "HEAD", "/.well-known/mcp/server-card.json");
    for (const response of [card, legacy]) {
      assert.equal(response.status, 200);
      assert.equal(response.body, "");
      assert.equal(response.headers["content-type"], "application/mcp-server-card+json; charset=utf-8");
      assert.equal(response.headers["access-control-allow-methods"], "GET, HEAD, OPTIONS");
      assert.equal(response.headers["access-control-allow-headers"], "Accept, Content-Type, If-None-Match");
    }
    assert.equal(catalog.status, 200);
    assert.equal(catalog.body, "");
    assert.equal(catalog.headers["content-type"], "application/ai-catalog+json; charset=utf-8");
    const getCard = await httpCall(address.port, "GET", "/mcp/server-card");
    assert.equal(getCard.headers["content-type"], card.headers["content-type"]);
    assert.equal(getCard.headers.etag, card.headers.etag);
    assert.ok(getCard.body.length > 0);
  } finally {
    server.close();
  }

  const assets = {
    cardBody: bundle.cardJson,
    cardEtag: bundle.cardEtag,
    catalogBody: bundle.catalogJson,
    catalogEtag: bundle.catalogEtag,
  };
  const headCard = await handleRequest(new Request("http://127.0.0.1/mcp/server-card", { method: "HEAD" }), {}, bundle.manifest, assets);
  const headCatalog = await handleRequest(new Request("http://127.0.0.1/.well-known/ai-catalog.json", { method: "HEAD" }), {}, bundle.manifest, assets);
  assert.equal(headCard.status, 200);
  assert.equal(await headCard.text(), "");
  assert.equal(headCard.headers.get("content-type"), "application/mcp-server-card+json; charset=utf-8");
  assert.equal(headCard.headers.get("access-control-allow-methods"), "GET, HEAD, OPTIONS");
  assert.equal(headCatalog.status, 200);
  assert.equal(await headCatalog.text(), "");
  assert.equal(headCatalog.headers.get("content-type"), "application/ai-catalog+json; charset=utf-8");
  assert.equal(headCatalog.headers.get("access-control-allow-headers"), "Accept, Content-Type, If-None-Match");
});
