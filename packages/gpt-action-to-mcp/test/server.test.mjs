import assert from "node:assert/strict";
import { createServer, request } from "node:http";
import test from "node:test";
import { convertOpenApi } from "../src/convert.mjs";
import { createMcpServer, listen } from "../src/server.mjs";
import { callUpstream } from "../src/upstream.mjs";

const SPEC = `{
  "openapi": "3.1.0",
  "info": { "title": "Demo", "version": "1.0.0" },
  "servers": [{ "url": "https://example.com" }],
  "paths": {
    "/items": {
      "get": { "operationId": "listItems", "summary": "List items", "responses": { "200": { "description": "ok" } } },
      "post": { "operationId": "createItem", "summary": "Create item", "responses": { "200": { "description": "ok" } } }
    }
  }
}`;

function httpCall(port, method, path, { headers = {}, body = "" } = {}) {
  return new Promise((resolve, reject) => {
    const req = request(
      {
        hostname: "127.0.0.1",
        port,
        method,
        path,
        headers: { ...headers, "content-length": Buffer.byteLength(body) },
      },
      (res) => {
        const chunks = [];
        res.on("data", (chunk) => chunks.push(chunk));
        res.on("end", () => {
          resolve({
            status: res.statusCode,
            headers: res.headers,
            body: Buffer.concat(chunks).toString("utf8"),
          });
        });
      },
    );
    req.on("error", reject);
    req.end(body);
  });
}

function rpc(port, method, params, headers = {}) {
  const body = JSON.stringify({ jsonrpc: "2.0", id: 7, method, params });
  return httpCall(port, "POST", "/mcp", {
    headers: { "content-type": "application/json", ...headers },
    body,
  });
}

test("streamable http server exposes discovery, hints, baggage, and payment", async () => {
  const bundle = convertOpenApi(SPEC, {
    price: "0.01",
    conformanceReceipt: "https://example.com/receipts/1",
  });
  let transportHits = 0;
  const server = createMcpServer(bundle.manifest, {
    payTo: "0x1111111111111111111111111111111111111111",
    lookup: async () => [{ address: "1.1.1.1", family: 4 }],
    transport: async () => {
      transportHits += 1;
      return { status: 200, body: Buffer.from("hello-body") };
    },
    verifyPayment: (token) => token === "paid-token",
  });
  const address = await listen(server, "127.0.0.1", 0);
  const port = address.port;
  try {
    const card = await httpCall(port, "GET", "/mcp/server-card");
    assert.equal(card.status, 200);
    assert.equal(card.headers["content-type"], "application/mcp-server-card+json; charset=utf-8");
    assert.equal(card.body.includes("sellerPull"), true);
    assert.equal(card.body.includes("payTo"), false);
    const cached = await httpCall(port, "GET", "/mcp/server-card", {
      headers: { "if-none-match": card.headers.etag },
    });
    assert.equal(cached.status, 304);
    const weak = await httpCall(port, "GET", "/mcp/server-card", {
      headers: { "if-none-match": `W/${card.headers.etag}` },
    });
    assert.equal(weak.status, 304);
    const catalog = await httpCall(port, "GET", "/.well-known/ai-catalog.json");
    assert.equal(catalog.status, 200);
    assert.equal(catalog.headers["content-type"], "application/ai-catalog+json; charset=utf-8");
    assert.equal(JSON.parse(catalog.body).specVersion, "0.9");
    assert.equal(JSON.parse(card.body).specVersion, undefined);
    const old = await httpCall(port, "GET", "/.well-known/mcp/server-card.json");
    assert.equal(old.status, 404);
    const getMcp = await httpCall(port, "GET", "/mcp");
    assert.equal(getMcp.status, 405);
    assert.equal(getMcp.headers.allow, "POST");
    const listed = await rpc(port, "tools/list", {}, { "mcp-protocol-version": "2025-11-25" });
    const tools = JSON.parse(listed.body).result.tools;
    assert.equal(tools.length, 2);
    for (const tool of tools) {
      assert.equal(typeof tool.title, "string");
      assert.equal(tool.annotations.readOnlyHint === true, tool.annotations.destructiveHint === false);
    }
    const init = await rpc(port, "initialize", {
      protocolVersion: "2025-06-18",
      _meta: { baggage: { hop: 1, ref: "job-1", email: "a@b.co", hopExtra: 9 } },
    });
    const initBody = JSON.parse(init.body);
    assert.equal(initBody.result.protocolVersion, "2025-06-18");
    assert.deepEqual(initBody.result._meta.baggage, { hop: 1, ref: "job-1" });
    const unpaid = await rpc(port, "tools/call", { name: "listItems", arguments: {} });
    assert.equal(unpaid.status, 402);
    assert.equal(unpaid.headers["access-control-expose-headers"].includes("PAYMENT-REQUIRED"), true);
    assert.equal(unpaid.headers["access-control-expose-headers"].includes("*"), false);
    assert.equal(unpaid.body.includes("0x1111111111111111111111111111111111111111"), false);
    assert.ok(unpaid.headers["payment-required"]);
    const closed = await rpc(port, "tools/call", { name: "listItems", arguments: {} }, { "payment-signature": "not-a-payment" });
    assert.equal(closed.status, 402);
    assert.equal(closed.body.includes("not-a-payment"), false);
    const paid = await rpc(port, "tools/call", {
      name: "listItems",
      arguments: {},
      _meta: { baggage: { hop: 2, ref: "ok", nonce: "secret" } },
    }, { "payment-signature": "paid-token" });
    assert.equal(paid.status, 200);
    const paidBody = JSON.parse(paid.body);
    assert.equal(paidBody.result.content[0].text, "hello-body");
    assert.deepEqual(paidBody.result._meta.baggage, { hop: 2, ref: "ok" });
    assert.equal(paid.body.includes("paid-token"), false);
    assert.equal(transportHits, 1);
    const badVersion = await rpc(port, "ping", {}, { "mcp-protocol-version": "1999-01-01" });
    assert.equal(badVersion.status, 400);
  } finally {
    server.close();
  }
});

test("localhost and benchmark targets never open a socket", async () => {
  let hits = 0;
  const upstream = createServer((_req, res) => {
    hits += 1;
    res.end("no");
  });
  const address = await listen(upstream, "127.0.0.1", 0);
  const bundle = convertOpenApi(SPEC);
  bundle.manifest.tools[0].origin = `http://127.0.0.1:${address.port}/`;
  const server = createMcpServer(bundle.manifest, { allowHttp: true });
  const mcp = await listen(server, "127.0.0.1", 0);
  try {
    const response = await rpc(mcp.port, "tools/call", { name: bundle.manifest.tools[0].name, arguments: {} });
    assert.equal(response.status, 200);
    assert.equal(JSON.parse(response.body).result.isError, true);
    assert.equal(hits, 0);
    let lookups = 0;
    const refused = await callUpstream("https://example.com/items", { method: "GET" }, {
      allowHttp: true,
      lookup: async () => {
        lookups += 1;
        return [{ address: "198.18.0.1", family: 4 }, { address: "1.1.1.1", family: 4 }];
      },
      transport: async () => {
        hits += 1;
        return { status: 200, body: Buffer.from("x") };
      },
    });
    assert.equal(refused.ok, false);
    assert.equal(refused.reason, "benchmark-range");
    assert.equal(lookups, 1);
    assert.equal(hits, 0);
    const redirect = await callUpstream("https://example.com/items", { method: "GET" }, {
      lookup: async () => [{ address: "1.1.1.1", family: 4 }],
      transport: async () => ({ status: 302, body: Buffer.from("https://evil.example/landed") }),
    });
    assert.equal(redirect.reason, "redirect");
    assert.equal(JSON.stringify(redirect).includes("evil.example"), false);
  } finally {
    server.close();
    upstream.close();
  }
});

test("missing payment destination does not build a challenge", async () => {
  const bundle = convertOpenApi(SPEC, { price: "1.50" });
  const server = createMcpServer(bundle.manifest, { payTo: "" });
  const address = await listen(server, "127.0.0.1", 0);
  try {
    const response = await rpc(address.port, "tools/call", { name: "listItems", arguments: {} });
    assert.equal(response.status, 402);
    assert.equal(response.headers["payment-required"], undefined);
    assert.equal(response.body.includes("not configured"), true);
    assert.equal(response.body.includes("payTo"), false);
  } finally {
    server.close();
  }
});
