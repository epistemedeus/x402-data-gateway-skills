import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { after, before, test } from "node:test";
import { createExpressMiddleware, createFetchHandler, createVercelHandler } from "../src/index.mjs";
import { createNodeMiddleware } from "../src/adapters/node.mjs";
import { KECCAK_DOMAIN, keccak256Hex, keccak256Prefixed, sponge256Hex } from "../src/keccak256.mjs";
import { sha256Hex } from "../src/sha256.mjs";
import { RailConfigError } from "../src/discovery.mjs";

const PAYTO = `0x${"11".repeat(20)}`;
const config = {
  origin: "https://example.com",
  displayName: "Example",
  serverName: "example-agent",
  description: "Paid agent API.",
  payTo: PAYTO,
  routes: [{ path: "/paid", amount: "1000", description: "Read the resource" }],
};

const EMPTY = "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470";
const ABC = "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45";
const FOX = "4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15";
const FOX_TEXT = "The quick brown fox jumps over the lazy dog";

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

function expressResult(method, path, headers = {}) {
  const mw = createExpressMiddleware(config);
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
  let nexted = false;
  mw({ method, url: path, headers }, res, () => {
    nexted = true;
  });
  return { status: res.statusCode, body: res.body, headers: headerMap(res.headers), nexted };
}

function vercelResult(method, path, headers = {}) {
  const handler = createVercelHandler(config);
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
  handler({ method, url: path, headers }, res);
  return { status: res.statusCode, body: res.body, headers: headerMap(res.headers) };
}

async function fetchResult(method, path, headers = {}) {
  const handler = createFetchHandler(config);
  const response = await handler(new Request(`http://localhost${path}`, { method, headers }));
  return {
    status: response.status,
    body: await response.text(),
    headers: headerMap(response.headers),
  };
}

async function nodeResult(method, path, headers = {}) {
  const response = await fetch(`${baseUrl}${path}`, { method, headers });
  return {
    status: response.status,
    body: await response.text(),
    headers: headerMap(response.headers),
  };
}

async function allAdapters(method, path, headers = {}) {
  return {
    fetch: await fetchResult(method, path, headers),
    express: expressResult(method, path, headers),
    vercel: vercelResult(method, path, headers),
    node: await nodeResult(method, path, headers),
  };
}

function assertParity(results) {
  const names = Object.keys(results);
  const first = results[names[0]];
  for (const name of names.slice(1)) {
    const other = results[name];
    assert.equal(other.status, first.status, name);
    assert.equal(other.body, first.body, name);
    for (const key of ["content-type", "etag", "x-erc8004-response-hash", "access-control-allow-origin"]) {
      assert.equal(other.headers[key], first.headers[key], `${name} ${key}`);
    }
  }
  return first;
}

test("keccak256 uses 0x01 padding and the canonical vectors", () => {
  assert.equal(KECCAK_DOMAIN, 0x01);
  assert.equal(keccak256Hex(""), EMPTY);
  assert.equal(keccak256Hex("abc"), ABC);
  assert.equal(keccak256Hex(FOX_TEXT), FOX);
  assert.notEqual(keccak256Hex(""), createHash("sha3-256").update("").digest("hex"));
  for (const sample of ["", "abc", FOX_TEXT, "x".repeat(200), "y".repeat(135), "z".repeat(136), "m".repeat(137)]) {
    assert.equal(sponge256Hex(sample, 0x06), createHash("sha3-256").update(sample).digest("hex"), sample.length);
    assert.equal(sha256Hex(sample), createHash("sha256").update(sample).digest("hex"), sample.length);
  }
});

test("catalog is specVersion 0.9 and the server card omits specVersion", async () => {
  const catalog = assertParity(await allAdapters("GET", "/.well-known/ai-catalog.json"));
  const body = JSON.parse(catalog.body);
  assert.equal(body.specVersion, "0.9");
  assert.equal(body.host.displayName, "Example");
  assert.equal(body.entries.length, 1);
  assert.equal(body.entries[0].identifier, "urn:air:example.com:mcp:example-agent");
  assert.equal(body.entries[0].type, "application/mcp-server-card+json");
  assert.equal(body.entries[0].url, "https://example.com/mcp/server-card");
  assert.equal("data" in body.entries[0], false);
  assert.match(catalog.headers["content-type"], /application\/ai-catalog\+json/);
  assert.match(catalog.headers["content-type"], /charset=utf-8/);
  assert.equal(catalog.headers["access-control-allow-origin"], "*");
  assert.equal(catalog.headers.etag, `"${sha256Hex(catalog.body)}"`);
  assert.equal(catalog.headers["x-erc8004-response-hash"], keccak256Prefixed(catalog.body));
  assert.match(catalog.headers["access-control-expose-headers"], /ETag/);
  assert.match(catalog.headers["access-control-expose-headers"], /X-ERC8004-Response-Hash/);

  const card = assertParity(await allAdapters("GET", "/mcp/server-card"));
  const legacy = assertParity(await allAdapters("GET", "/.well-known/mcp/server-card.json"));
  assert.equal(card.body, legacy.body);
  const parsed = JSON.parse(card.body);
  assert.equal("specVersion" in parsed, false);
  assert.equal(parsed.name, "example-agent");
  assert.match(card.headers["content-type"], /application\/mcp-server-card\+json/);
  assert.match(card.headers["content-type"], /charset=utf-8/);
  assert.equal(card.headers["x-erc8004-response-hash"], legacy.headers["x-erc8004-response-hash"]);
  assert.equal(card.headers["x-erc8004-response-hash"], keccak256Prefixed(card.body));
});

test("registration and agent card stay free of specVersion and agentId", async () => {
  const registration = assertParity(await allAdapters("GET", "/.well-known/agent-registration.json"));
  const doc = JSON.parse(registration.body);
  assert.match(doc.type, /eip-8004#registration-v1/);
  assert.deepEqual(doc.registrations, []);
  assert.equal("agentId" in doc, false);
  assert.equal(registration.body.includes("agentId"), false);
  assert.match(registration.headers["content-type"], /charset=utf-8/);

  const agent = assertParity(await allAdapters("GET", "/.well-known/agent-card.json"));
  const card = JSON.parse(agent.body);
  assert.equal("specVersion" in card, false);
  assert.equal(card.protocolVersion, "0.3.0");
  assert.ok(Array.isArray(card.skills) && card.skills.length > 0);
  assert.equal(typeof card.capabilities, "object");
});

test("GET HEAD OPTIONS and conditional requests match across adapters", async () => {
  const path = "/.well-known/ai-catalog.json";
  const get = assertParity(await allAdapters("GET", path));
  const head = assertParity(await allAdapters("HEAD", path));
  assert.equal(head.status, 200);
  assert.equal(head.body, "");
  assert.equal(head.headers.etag, get.headers.etag);
  assert.equal(head.headers["x-erc8004-response-hash"], get.headers["x-erc8004-response-hash"]);
  assert.equal(head.headers["content-length"], String(Buffer.byteLength(get.body)));
  assert.match(head.headers["content-type"], /charset=utf-8/);

  const options = assertParity(await allAdapters("OPTIONS", path));
  assert.equal(options.status, 204);
  assert.equal(options.body, "");
  assert.match(options.headers.allow, /GET/);
  assert.match(options.headers.allow, /HEAD/);
  assert.match(options.headers.allow, /OPTIONS/);
  assert.match(options.headers["content-type"], /charset=utf-8/);
  assert.equal(options.headers["x-erc8004-response-hash"], get.headers["x-erc8004-response-hash"]);

  const exact = assertParity(await allAdapters("GET", path, { "If-None-Match": get.headers.etag }));
  assert.equal(exact.status, 304);
  assert.equal(exact.body, "");
  assert.equal(exact.headers.etag, get.headers.etag);

  const star = assertParity(await allAdapters("HEAD", path, { "If-None-Match": "*" }));
  assert.equal(star.status, 304);
  assert.equal(star.body, "");

  const listed = assertParity(await allAdapters("GET", path, { "If-None-Match": `W/"other", ${get.headers.etag}` }));
  assert.equal(listed.status, 304);

  const miss = assertParity(await allAdapters("GET", path, { "If-None-Match": 'W/"26eac46d7e6d6804e203701bd470bb15793604d12e592b4da127efeb53e3a01b"' }));
  assert.equal(miss.status, 200);
  assert.equal(miss.body, get.body);

  const queried = assertParity(await allAdapters("GET", `${path}?x=1`));
  assert.equal(queried.status, 400);
  assert.equal(JSON.parse(queried.body).error, "invalid_query");
  assert.equal(queried.headers["payment-required"], undefined);
});

test("catalog locators are exactly one of url or data", async () => {
  const { createAgentRail } = await import("../src/index.mjs");
  const inline = createAgentRail({
    origin: "https://example.com",
    displayName: "Example",
    serverName: "example-agent",
    entries: [{
      identifier: "urn:air:example.com:mcp:inline",
      type: "application/mcp-server-card+json",
      data: { name: "inline" },
    }],
  });
  const catalog = JSON.parse(inline.documents.catalog.body);
  assert.equal(catalog.specVersion, "0.9");
  assert.equal("url" in catalog.entries[0], false);
  assert.deepEqual(catalog.entries[0].data, { name: "inline" });
  assert.throws(
    () => createAgentRail({
      origin: "https://example.com",
      displayName: "Example",
      entries: [{
        identifier: "urn:air:example.com:mcp:both",
        type: "application/mcp-server-card+json",
        url: "https://example.com/mcp/server-card",
        data: { name: "both" },
      }],
    }),
    (error) => error instanceof RailConfigError && error.code === "catalog_entry_locator",
  );
  assert.throws(
    () => createAgentRail({ ...config, routes: [], specVersion: ["1", "0"].join(".") }),
    (error) => error.code === "catalog_spec_version",
  );
  assert.throws(
    () => createAgentRail({ ...config, routes: [], serverCard: { specVersion: "0.9" } }),
    (error) => error.code === "server_card_spec_version",
  );
  const skipped = expressResult("GET", "/missing");
  assert.equal(skipped.nexted, true);
});
