import assert from "node:assert/strict";
import { createServer } from "node:http";
import { after, before, test } from "node:test";
import { createNodeMiddleware } from "../src/adapters/node.mjs";
import {
  RailBudgetError,
  buildX402Challenge,
  createAgentRail,
  createExpressMiddleware,
  createFetchHandler,
  createVercelHandler,
  estimateHttp1Block,
  STOCK_CHALLENGE,
} from "../src/index.mjs";

const PAYTO = `0x${"11".repeat(20)}`;
const ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";

function sample(extra = {}) {
  return {
    url: "https://example.com/paid",
    description: "Read the resource",
    amount: "1000",
    network: "eip155:8453",
    asset: ASSET,
    payTo: PAYTO,
    httpMethod: "GET",
    realm: "example.com",
    currency: "usd",
    intent: "charge",
    paymentMethod: "tempo",
    ...extra,
  };
}

const config = {
  origin: "https://example.com",
  displayName: "Example",
  serverName: "example-agent",
  description: "Paid agent API.",
  payTo: PAYTO,
  asset: ASSET,
  routes: [{ path: "/paid", amount: "1000", description: "Read the resource" }],
};

let baseUrl;
let server;

before(async () => {
  const middleware = createNodeMiddleware(config);
  server = createServer((req, res) => middleware(req, res));
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
});

after(async () => {
  await new Promise((resolve, reject) => server.close((error) => (error ? reject(error) : resolve())));
});

function headerMap(headers) {
  const out = {};
  if (headers && typeof headers.get === "function") {
    headers.forEach((value, key) => {
      out[key.toLowerCase()] = value;
    });
    return out;
  }
  for (const [key, value] of Object.entries(headers || {})) out[key.toLowerCase()] = String(value);
  return out;
}

function localResult(handler, method, path, headers = {}) {
  const res = {
    statusCode: 0,
    headers: {},
    body: "",
    setHeader(name, value) {
      this.headers[name] = value;
    },
    end(body) {
      this.body = body == null ? "" : body;
    },
  };
  if (handler.length >= 3) handler({ method, url: path, headers }, res, () => {});
  else handler({ method, url: path, headers }, res);
  return { status: res.statusCode, body: res.body, headers: headerMap(res.headers) };
}

function decodePayment(value) {
  return JSON.parse(Buffer.from(value, "base64").toString("utf8"));
}

test("stock challenge and 100 price and route combinations stay inside the budget", () => {
  assert.ok(STOCK_CHALLENGE.valueBytes <= 6500);
  assert.ok(STOCK_CHALLENGE.blockBytes < 8192);
  assert.equal(estimateHttp1Block(STOCK_CHALLENGE.headers), STOCK_CHALLENGE.blockBytes);
  for (let i = 0; i < 100; i += 1) {
    const built = buildX402Challenge(sample({
      url: `https://example.com/r/${i}`,
      description: `Route ${i} price ${i + 1}`,
      amount: String(i + 1),
      httpMethod: i % 2 === 0 ? "GET" : "POST",
    }));
    assert.ok(built.valueBytes <= 6500, String(i));
    assert.ok(built.blockBytes < 8192, String(i));
    assert.equal(estimateHttp1Block(built.headers), built.blockBytes);
    assert.equal(built.headers["Access-Control-Allow-Origin"], "*");
    const expose = built.headers["Access-Control-Expose-Headers"];
    for (const name of ["PAYMENT-REQUIRED", "WWW-Authenticate", "Payment-Receipt", "ETag", "X-ERC8004-Response-Hash"]) {
      assert.match(expose, new RegExp(name));
    }
    assert.match(built.headers["WWW-Authenticate"], /^Payment /);
    assert.match(built.headers["WWW-Authenticate"], /method="tempo"/);
    const doc = decodePayment(built.value);
    assert.equal(doc.x402Version, 2);
    assert.equal(typeof doc.extensions.bazaar.info, "object");
    assert.equal(typeof doc.extensions.bazaar.schema, "object");
    assert.equal(doc.resource.url, `https://example.com/r/${i}`);
  }
});

test("oversized payment values and header blocks fail closed", () => {
  let best = 1;
  let low = 1;
  let high = 7000;
  while (low <= high) {
    const mid = (low + high) >> 1;
    try {
      const built = buildX402Challenge(sample({ description: "d".repeat(mid) }));
      assert.ok(built.valueBytes <= 6500);
      best = mid;
      low = mid + 1;
    } catch (error) {
      assert.ok(error instanceof RailBudgetError);
      assert.equal(error.code, "payment_required_value");
      high = mid - 1;
    }
  }
  assert.throws(
    () => buildX402Challenge(sample({ description: "d".repeat(best + 1) })),
    (error) => error instanceof RailBudgetError && error.code === "payment_required_value",
  );
  assert.throws(
    () => buildX402Challenge(sample({ metadata: { note: "n".repeat(7000) } })),
    (error) => error instanceof RailBudgetError && error.code === "payment_required_value",
  );
  assert.throws(
    () => buildX402Challenge(sample({ extensions: { pad: "p".repeat(7000) } })),
    (error) => error instanceof RailBudgetError && error.code === "payment_required_value",
  );

  const base = buildX402Challenge(sample());
  const overhead = new TextEncoder().encode("X-Budget-Pad: \r\n").length;
  const room = 8191 - base.blockBytes - overhead;
  assert.ok(room > 0);
  const fitted = buildX402Challenge(sample({ extraHeaders: { "X-Budget-Pad": "a".repeat(room) } }));
  assert.equal(fitted.blockBytes, 8191);
  assert.ok(fitted.valueBytes <= 6500);
  assert.throws(
    () => buildX402Challenge(sample({ extraHeaders: { "X-Budget-Pad": "a".repeat(room + 1) } })),
    (error) => error instanceof RailBudgetError && error.code === "http1_header_block",
  );
  assert.throws(
    () => buildX402Challenge(sample({ description: "user\uFF20example.com" })),
    (error) => error.code === "challenge_pii",
  );
  assert.throws(
    () => createAgentRail({
      ...config,
      routes: [{ path: "/paid", amount: "1000", description: "d".repeat(best + 1) }],
    }),
    (error) => error instanceof RailBudgetError,
  );
});

test("OpenAPI 3.1 offers and live 402 responses agree across adapters", async () => {
  const rail = createAgentRail(config);
  assert.equal(rail.openapi.openapi, "3.1.0");
  const offers = rail.openapi.paths["/paid"].get["x-payment-info"].offers;
  assert.equal(offers.length, 1);
  for (const key of ["amount", "currency", "description", "intent", "method"]) {
    assert.equal(typeof offers[0][key], "string");
    assert.ok(offers[0][key].length > 0);
  }
  assert.equal(offers[0].method, "tempo");
  assert.equal(offers[0].intent, "charge");
  assert.equal(offers[0].amount, "1000");
  assert.equal(offers[0].currency, "usd");

  const fetchHandler = createFetchHandler(config);
  const express = createExpressMiddleware(config);
  const vercel = createVercelHandler(config);
  const fetchResponse = await fetchHandler(new Request("http://localhost/paid"));
  const fetchPacked = {
    status: fetchResponse.status,
    body: await fetchResponse.text(),
    headers: headerMap(fetchResponse.headers),
  };
  const expressPacked = localResult(express, "GET", "/paid");
  const vercelPacked = localResult(vercel, "GET", "/paid");
  const nodeResponse = await fetch(`${baseUrl}/paid`);
  const nodePacked = {
    status: nodeResponse.status,
    body: await nodeResponse.text(),
    headers: headerMap(nodeResponse.headers),
  };
  for (const packed of [fetchPacked, expressPacked, vercelPacked, nodePacked]) {
    assert.equal(packed.status, 402);
    const payload = JSON.parse(packed.body);
    assert.equal(payload.isReceipt, false);
    assert.equal(payload.buyerMetrics, false);
    assert.equal(payload.falseEdgesAdmitted, 0);
    assert.equal(payload.charged, false);
    assert.equal(packed.headers["access-control-allow-origin"], "*");
    assert.match(packed.headers["access-control-expose-headers"], /PAYMENT-REQUIRED/);
    assert.match(packed.headers["www-authenticate"], /^Payment /);
    assert.match(packed.headers["content-type"], /charset=utf-8/);
    const doc = decodePayment(packed.headers["payment-required"]);
    assert.equal(doc.x402Version, 2);
    assert.ok(doc.extensions.bazaar.schema);
    assert.equal(packed.headers["payment-required"], fetchPacked.headers["payment-required"]);
    assert.equal(packed.body, fetchPacked.body);
  }

  const qaResponse = await fetchHandler(new Request("http://localhost/paid", {
    headers: { "X-Pilot-QA": "1" },
  }));
  const qa = await qaResponse.json();
  assert.equal(qaResponse.status, 402);
  assert.equal(qa.isReceipt, false);
  assert.equal(qa.buyerMetrics, false);
  assert.equal(qa.partition, "qa");
  assert.equal(qa.falseEdgesAdmitted, 0);
});
