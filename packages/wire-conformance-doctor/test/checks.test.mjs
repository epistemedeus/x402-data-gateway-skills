import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { createServer } from "node:http";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";
import { diagnose, hashReceipt } from "../src/diagnose.mjs";
import { keccak256Hex } from "../src/keccak256.mjs";
import { generatePatch } from "../src/patches/index.mjs";
import { AI_CATALOG, PAYMENT, SERVER_CARD } from "../src/patches/templates.mjs";
import { assessAddress, assertPublicUrl } from "../src/ssrf.mjs";

const OPTS = { allowLoopback: true, timeoutMs: 2000 };

function b64(value) {
  return Buffer.from(JSON.stringify(value), "utf8").toString("base64");
}

function sizedPayment(min, max) {
  for (let n = 200; n < 20000; n += 25) {
    const encoded = b64({
      x402Version: 2,
      accepts: [{ scheme: "exact", network: "eip155:8453" }],
      extensions: { bazaar: { note: "n".repeat(n) } },
    });
    const bytes = Buffer.byteLength(encoded);
    if (bytes >= min && bytes <= max) return encoded;
  }
  throw new Error("pad_miss");
}

const GOOD_PAYMENT = b64(PAYMENT);
const WARN_PAYMENT = sizedPayment(6600, 7000);
const BIG_PAYMENT = sizedPayment(9000, 12000);
const NO_BAZAAR = b64({ x402Version: 2, accepts: [{ scheme: "exact", network: "eip155:8453" }] });

function listen(handler) {
  const server = createServer((req, res) => {
    Promise.resolve(handler(req, res)).catch((error) => {
      if (!res.headersSent) res.statusCode = 500;
      res.end(String(error && error.message || "error"));
    });
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({
        port,
        base: `http://127.0.0.1:${port}`,
        close: () => new Promise((done) => {
          server.closeAllConnections?.();
          server.close(() => done());
        }),
      });
    });
  });
}

function readRaw(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

function serveDoc(req, res, json, type) {
  const body = JSON.stringify(json);
  const etag = `"${createHash("sha256").update(body).digest("hex")}"`;
  const cors = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    Allow: "GET, HEAD, OPTIONS",
  };
  const method = req.method || "GET";
  if (method === "OPTIONS") {
    res.writeHead(204, cors);
    res.end();
    return;
  }
  const inm = req.headers["if-none-match"] || "";
  const matched = String(inm).split(",").some((part) => part.trim() === "*" || part.trim() === etag);
  if (matched && (method === "GET" || method === "HEAD")) {
    res.writeHead(304, { ...cors, ETag: etag });
    res.end();
    return;
  }
  res.writeHead(200, { ...cors, "Content-Type": type, ETag: etag });
  if (method === "HEAD") res.end();
  else res.end(body);
}

async function loadPatch(framework, code) {
  const patch = generatePatch({ framework, codes: [code] });
  const dir = await mkdtemp(join(tmpdir(), "wire-doctor-"));
  const file = join(dir, "patch.mjs");
  await writeFile(file, patch.source);
  const mod = await import(pathToFileURL(file).href);
  return {
    mod,
    cleanup: () => rm(dir, { recursive: true, force: true }),
  };
}

async function adaptFetch(fetchFn, req, res) {
  const url = `http://${req.headers.host}${req.url}`;
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const body = Buffer.concat(chunks);
  const headers = new Headers();
  for (const [key, value] of Object.entries(req.headers)) {
    if (["host", "connection", "content-length", "transfer-encoding", "keep-alive"].includes(key)) continue;
    if (value != null) headers.set(key, Array.isArray(value) ? value.join(", ") : String(value));
  }
  const init = { method: req.method, headers };
  if (req.method !== "GET" && req.method !== "HEAD") init.body = body;
  const response = await fetchFn(new Request(url, init));
  const buf = Buffer.from(await response.arrayBuffer());
  const out = {};
  response.headers.forEach((value, key) => {
    out[key] = value;
  });
  res.writeHead(response.status, out);
  if (req.method === "HEAD") res.end();
  else res.end(buf);
}

async function startPatch(framework, code) {
  const loaded = await loadPatch(framework, code);
  const handler = framework === "express"
    ? loaded.mod.handle
    : framework === "vercel"
      ? loaded.mod.default
      : (req, res) => adaptFetch(loaded.mod.default.fetch.bind(loaded.mod.default), req, res);
  const server = await listen(handler);
  return { ...server, cleanup: loaded.cleanup };
}

function targetFor(protocol, base) {
  if (protocol === "mcp") return `${base}/mcp`;
  if (protocol === "x402" || protocol === "mpp") return `${base}/paid`;
  return `${base}/`;
}

async function startMcpDefect(kind) {
  const loaded = await loadPatch("express", "sep2127_missing_canonical_server_card");
  const server = await listen(async (req, res) => {
    const path = String(req.url || "/").split("?")[0];
    if (kind === "card" && path.endsWith("/server-card")) {
      res.writeHead(404, { "Access-Control-Allow-Origin": "*" });
      res.end();
      return;
    }
    if (kind === "catalog" && path === "/.well-known/ai-catalog.json") {
      res.writeHead(404, { "Access-Control-Allow-Origin": "*" });
      res.end();
      return;
    }
    if (kind === "catalog-spec" && path === "/.well-known/ai-catalog.json") {
      serveDoc(req, res, { ...AI_CATALOG, specVersion: "1.0" }, "application/ai-catalog+json; charset=utf-8");
      return;
    }
    if (kind === "card-spec" && path.endsWith("/server-card")) {
      serveDoc(req, res, { ...SERVER_CARD, specVersion: "1.0" }, "application/mcp-server-card+json; charset=utf-8");
      return;
    }
    if ((kind === "hints" || kind === "tools" || kind === "init") && req.method === "POST") {
      if (kind === "init") {
        res.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
        res.end("no");
        return;
      }
      const msg = JSON.parse(await readRaw(req));
      const headers = { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*" };
      if (msg.method === "initialize") {
        res.writeHead(200, headers);
        res.end(JSON.stringify({
          jsonrpc: "2.0",
          id: msg.id,
          result: {
            protocolVersion: "2025-11-25",
            capabilities: { tools: {} },
            serverInfo: { name: "replace-me", version: "1.0.0" },
          },
        }));
        return;
      }
      res.writeHead(200, headers);
      if (kind === "hints") {
        res.end(JSON.stringify({
          jsonrpc: "2.0",
          id: msg.id,
          result: { tools: [{ name: "write", description: "Write", inputSchema: { type: "object", properties: {} } }] },
        }));
        return;
      }
      res.end(JSON.stringify({ jsonrpc: "2.0", id: msg.id, error: { code: -32601, message: "no" } }));
      return;
    }
    await loaded.mod.handle(req, res);
  });
  return { ...server, cleanup: loaded.cleanup };
}

function x402Handler(mode) {
  return (req, res) => {
    let status = 402;
    let value = GOOD_PAYMENT;
    let expose = "PAYMENT-REQUIRED";
    if (mode === "overflow") value = BIG_PAYMENT;
    if (mode === "warn") value = WARN_PAYMENT;
    if (mode === "cors") expose = "Content-Type";
    if (mode === "bazaar") value = NO_BAZAAR;
    if (mode === "invalid") value = "%%%not-json%%%";
    if (mode === "status") status = 200;
    const headers = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Expose-Headers": expose,
      "Content-Type": "application/json; charset=utf-8",
    };
    if (mode !== "status") headers["PAYMENT-REQUIRED"] = value;
    if (req.method === "OPTIONS") {
      res.writeHead(204, headers);
      res.end();
      return;
    }
    res.writeHead(status, headers);
    if (req.method === "HEAD") res.end();
    else res.end("{\"error\":\"payment_required\"}");
  };
}

const OPENAPI = {
  openapi: "3.1.0",
  info: { title: "Replace Me", version: "1.0.0" },
  paths: {
    "/paid": {
      get: {
        responses: {
          "402": {
            description: "Payment required",
            "x-payment-info": {
              offers: [{ amount: "1000", currency: "USD", description: "Read", intent: "charge", method: "tempo" }],
            },
          },
        },
      },
    },
  },
};

function mppHandler({ expose, openapi }) {
  return (req, res) => {
    const path = String(req.url || "/").split("?")[0];
    if (path === "/openapi.json") {
      if (!openapi) {
        res.writeHead(404);
        res.end();
        return;
      }
      res.writeHead(200, { "Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*" });
      res.end(JSON.stringify(OPENAPI));
      return;
    }
    const headers = {
      "Access-Control-Allow-Origin": "*",
      "Content-Type": "application/json; charset=utf-8",
      "WWW-Authenticate": 'Payment realm="example.invalid", intent="charge", method="tempo", amount="1000", currency="USD"',
    };
    if (expose) headers["Access-Control-Expose-Headers"] = "WWW-Authenticate, Payment-Receipt";
    res.writeHead(402, headers);
    if (req.method === "HEAD") res.end();
    else res.end("{\"error\":\"payment_required\"}");
  };
}

function registration(extra = {}) {
  return {
    type: "https://eips.ethereum.org/EIPS/eip-8004#registration-v1",
    name: "replace-me",
    registrations: [],
    ...extra,
  };
}

async function closeAll(server) {
  await server.close();
  if (server.cleanup) await server.cleanup();
}

const LOOPS = [
  { code: "sep2127_missing_canonical_server_card", protocol: "mcp", start: () => startMcpDefect("card") },
  { code: "sep2127_missing_ai_catalog", protocol: "mcp", start: () => startMcpDefect("catalog") },
  { code: "mcp_missing_readonly_hint", protocol: "mcp", start: () => startMcpDefect("hints") },
  { code: "mcp_initialize_failed", protocol: "mcp", start: () => startMcpDefect("init") },
  { code: "mcp_tools_list_failed", protocol: "mcp", start: () => startMcpDefect("tools") },
  { code: "cors_missing_payment_required", protocol: "x402", start: () => listen(x402Handler("cors")) },
  { code: "x402_header_overflow_8192", protocol: "x402", start: () => listen(x402Handler("overflow")) },
  { code: "x402_header_over_6500", protocol: "x402", start: () => listen(x402Handler("warn")), warn: true },
  { code: "x402_missing_bazaar_extension", protocol: "x402", start: () => listen(x402Handler("bazaar")) },
  { code: "x402_invalid_payment_required", protocol: "x402", start: () => listen(x402Handler("invalid")) },
  { code: "x402_not_402", protocol: "x402", start: () => listen(x402Handler("status")) },
  { code: "a2a_invalid_or_missing_card", protocol: "a2a", start: () => listen((req, res) => { res.writeHead(404); res.end(); }) },
  { code: "mpp_missing_payment_expose", protocol: "mpp", start: () => listen(mppHandler({ expose: false, openapi: true })) },
  { code: "mpp_missing_openapi_offers", protocol: "mpp", start: () => listen(mppHandler({ expose: true, openapi: false })) },
  { code: "erc8004_invalid_registration", protocol: "erc8004", start: () => listen((req, res) => { res.writeHead(404); res.end(); }) },
  {
    code: "erc8004_fabricated_zero_hash",
    protocol: "erc8004",
    start: () => listen((req, res) => {
      const body = JSON.stringify(registration({ marker: `0x${"0".repeat(64)}` }));
      res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
      res.end(body);
    }),
  },
  {
    code: "erc8004_response_hash_mismatch",
    protocol: "erc8004",
    start: () => listen((req, res) => {
      const body = JSON.stringify(registration());
      res.writeHead(200, {
        "Content-Type": "application/json; charset=utf-8",
        "X-ERC8004-Response-Hash": `0x${"ab".repeat(32)}`,
      });
      res.end(body);
    }),
  },
];

for (const item of LOOPS) {
  test(`closed loop ${item.code}`, async () => {
    const failing = await item.start();
    try {
      const before = await diagnose(targetFor(item.protocol, failing.base), { ...OPTS, protocols: [item.protocol] });
      assert.deepEqual(before.failureCodes, [item.code], JSON.stringify(before.protocols));
      assert.equal(before.verdict, item.warn ? "warn" : "fail");
      assert.equal(before.receipt.sellerPull, true);
      assert.equal(before.receipt.nonzero, false);
      assert.equal(before.receipt.settlementBacked, false);
      assert.equal(Object.hasOwn(before.receipt, "responseHash"), false);
      assert.equal(hashReceipt(before.receipt).responseHash, before.responseHash);
    } finally {
      await closeAll(failing);
    }
    for (const framework of ["express", "cloudflare", "vercel"]) {
      const fixed = await startPatch(framework, item.code);
      try {
        const after = await diagnose(targetFor(item.protocol, fixed.base), { ...OPTS, protocols: [item.protocol] });
        assert.equal(after.verdict, "pass", `${framework} ${JSON.stringify(after.protocols)}`);
        assert.deepEqual(after.failureCodes, []);
      } finally {
        await closeAll(fixed);
      }
    }
  });
}

test("catalog specVersion 1.0 and a server card specVersion fail SEP-2127", async () => {
  for (const kind of ["catalog-spec", "card-spec"]) {
    const server = await startMcpDefect(kind);
    try {
      const report = await diagnose(`${server.base}/mcp`, { ...OPTS, protocols: ["mcp"] });
      const expected = kind === "catalog-spec"
        ? ["sep2127_missing_ai_catalog"]
        : ["sep2127_missing_canonical_server_card"];
      assert.deepEqual(report.failureCodes, expected, JSON.stringify(report.protocols));
    } finally {
      await closeAll(server);
    }
  }
});

test("keccak256 matches canonical vectors and differs from SHA3-256", () => {
  assert.equal(keccak256Hex(""), "0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470");
  assert.equal(keccak256Hex("abc"), "0x4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45");
  assert.equal(
    keccak256Hex("The quick brown fox jumps over the lazy dog"),
    "0x4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15",
  );
  assert.equal(keccak256Hex("hello"), "0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8");
  const long = "a".repeat(200);
  assert.equal(keccak256Hex(long), "0x96ea54061def936c4be90b518992fdc6f12f535068a256229aca54267b4d084d");
  const sha3 = `0x${createHash("sha3-256").update("").digest("hex")}`;
  assert.notEqual(sha3, keccak256Hex(""));
});

test("address guard blocks private, 6to4, Teredo, and non-loopback loopback bypass", async () => {
  assert.equal(assessAddress("8.8.8.8").blocked, false);
  assert.equal(assessAddress("10.1.2.3").reason, "private");
  assert.equal(assessAddress("172.16.5.4").reason, "private");
  assert.equal(assessAddress("172.32.0.1").blocked, false);
  assert.equal(assessAddress("192.168.1.1").reason, "private");
  assert.equal(assessAddress("100.64.1.1").reason, "cgnat");
  assert.equal(assessAddress("169.254.169.254").reason, "link_local");
  assert.equal(assessAddress("127.0.0.1").reason, "loopback");
  assert.equal(assessAddress("::1").reason, "loopback");
  assert.equal(assessAddress("2002:808:808::").reason, "six_to_four");
  assert.equal(assessAddress("2001:0:4136:e378:8000:63bf:3fff:fdd2").reason, "teredo");
  assert.equal(assessAddress("fc00::1").reason, "ula");
  assert.equal(assessAddress("fe80::1").reason, "link_local");
  assert.equal(assessAddress("64:ff9b:1::808:808").reason, "nat64_local");
  assert.equal(assessAddress("64:ff9b::8.8.8.8").blocked, false);
  assert.equal(assessAddress("64:ff9b::10.0.0.1").blocked, true);
  assert.equal(assessAddress("::ffff:10.0.0.1").blocked, true);
  assert.equal(assessAddress("::ffff:1.1.1.1").blocked, false);

  await assert.rejects(() => assertPublicUrl("http://127.0.0.1/"), (error) => error.code === "scheme" || error.code === "loopback");
  const allowed = await assertPublicUrl("http://127.0.0.1:9/mcp", { allowLoopback: true });
  assert.equal(allowed.addresses[0].address, "127.0.0.1");
  const v6 = await assertPublicUrl("http://[::1]/mcp", { allowLoopback: true });
  assert.equal(v6.addresses[0].address, "::1");
  await assert.rejects(() => assertPublicUrl("http://10.0.0.1/", { allowLoopback: true }), (error) => error.code === "scheme");
  await assert.rejects(() => assertPublicUrl("https://10.0.0.1/", { allowLoopback: true }), (error) => error.code === "private");
  await assert.rejects(() => assertPublicUrl("https://[2002:808:808::]/"), (error) => error.code === "six_to_four");
  await assert.rejects(() => assertPublicUrl("https://[2001:0:4136:e378:8000:63bf:3fff:fdd2]/"), (error) => error.code === "teredo");
  await assert.rejects(() => assertPublicUrl("https://user:pass@example.com/"), (error) => error.code === "credentials");

  const blocked = await diagnose("https://10.1.2.3/paid", { ...OPTS, protocols: ["x402"] });
  assert.deepEqual(blocked.failureCodes, ["ssrf_blocked"]);
  assert.equal(blocked.verdict, "fail");
  const local = await diagnose("http://127.0.0.1:9/mcp", { protocols: ["a2a"], allowLoopback: false, timeoutMs: 500 });
  assert.ok(local.failureCodes.includes("ssrf_blocked"));
});
