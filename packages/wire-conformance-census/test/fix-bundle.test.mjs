import assert from "node:assert/strict";
import { createServer } from "node:http";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";
import { assertNoSensitiveValues, hashTarget } from "../src/anonymize.mjs";
import {
  FAILURE_CODES,
  buildFixBundles,
  expressSource,
  nginxSource,
  workerSource,
} from "../src/fix-bundle.mjs";
import { probeTarget } from "../src/probe.mjs";

const PROBE = { allowLoopbackForTests: true, timeoutMs: 2000 };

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
        base: `http://127.0.0.1:${port}`,
        close: () => new Promise((done) => server.close(done)),
      });
    });
  });
}

async function loadModule(source) {
  const dir = await mkdtemp(join(tmpdir(), "census-fix-"));
  const file = join(dir, "patch.mjs");
  await writeFile(file, source);
  const mod = await import(pathToFileURL(file).href);
  return { mod, cleanup: () => rm(dir, { recursive: true, force: true }) };
}

function payment(payload) {
  return Buffer.from(JSON.stringify(payload)).toString("base64");
}

function goodPayment() {
  return payment({
    x402Version: 2,
    accepts: [{ scheme: "exact", network: "eip155:8453" }],
    extensions: { bazaar: { discoverable: true } },
  });
}

function paddedPayment() {
  for (let size = 1000; size < 12000; size += 25) {
    const encoded = payment({
      x402Version: 2,
      accepts: [{ scheme: "exact", network: "eip155:8453" }],
      extensions: { bazaar: { discoverable: true }, pad: "a".repeat(size) },
    });
    const bytes = Buffer.byteLength(encoded);
    if (bytes >= 6600 && bytes <= 7200) return encoded;
  }
  throw new Error("pad_miss");
}

function x402Handler(headerValue, expose = "PAYMENT-REQUIRED") {
  return (req, res) => {
    const headers = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Expose-Headers": expose,
      "Content-Type": "application/json",
    };
    if (req.method === "OPTIONS") {
      res.writeHead(204, headers);
      res.end();
      return;
    }
    res.writeHead(402, { ...headers, "PAYMENT-REQUIRED": headerValue });
    res.end("{\"error\":\"payment_required\"}");
  };
}

const CARD = {
  $schema: "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
  name: "replace-me",
  remotes: [{ type: "streamable-http", url: "https://example.invalid/mcp" }],
};
const CATALOG = { specVersion: "2026-12-11", entries: [{ name: "replace-me" }] };

function mcpHandler({ card = true, catalog = true, hints = true } = {}) {
  return async (req, res) => {
    const path = req.url.split("?")[0];
    const cors = { "Access-Control-Allow-Origin": "*" };
    if (req.method === "GET" && path === "/.well-known/ai-catalog.json") {
      if (!catalog) {
        res.writeHead(404, cors);
        res.end();
        return;
      }
      res.writeHead(200, { ...cors, "Content-Type": "application/ai-catalog+json", ETag: "catalog-v1" });
      res.end(JSON.stringify(CATALOG));
      return;
    }
    if (req.method === "GET" && path === "/.well-known/mcp/server-card.json") {
      res.writeHead(200, { ...cors, "Content-Type": "application/mcp-server-card+json", ETag: "legacy-v1" });
      res.end(JSON.stringify(CARD));
      return;
    }
    if (req.method === "GET" && path.endsWith("/server-card")) {
      if (!card) {
        res.writeHead(404, cors);
        res.end();
        return;
      }
      res.writeHead(200, { ...cors, "Content-Type": "application/mcp-server-card+json", ETag: "card-v1" });
      res.end(JSON.stringify(CARD));
      return;
    }
    if (req.method === "POST") {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      const msg = JSON.parse(Buffer.concat(chunks).toString("utf8"));
      if (msg.method === "initialize") {
        res.writeHead(200, { ...cors, "Content-Type": "application/json" });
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
      if (msg.method === "tools/list") {
        const tool = {
          name: "read",
          inputSchema: { type: "object" },
        };
        if (hints) tool.annotations = { readOnlyHint: true };
        res.writeHead(200, { ...cors, "Content-Type": "application/json" });
        res.end(JSON.stringify({ jsonrpc: "2.0", id: msg.id, result: { tools: [tool] } }));
        return;
      }
    }
    res.writeHead(404, cors);
    res.end();
  };
}

function brokenFor(code) {
  if (code === "x402_header_overflow_8192") return { protocol: "x402", path: "/paid", handler: x402Handler("x".repeat(9000)) };
  if (code === "x402_header_over_6500") return { protocol: "x402", path: "/paid", handler: x402Handler(paddedPayment()) };
  if (code === "cors_missing_payment_required") return { protocol: "x402", path: "/paid", handler: x402Handler(goodPayment(), "Content-Type") };
  if (code === "x402_missing_bazaar_extension") {
    return {
      protocol: "x402",
      path: "/paid",
      handler: x402Handler(payment({
        x402Version: 2,
        accepts: [{ scheme: "exact", network: "eip155:8453" }],
      })),
    };
  }
  if (code === "sep2127_missing_canonical_server_card") return { protocol: "mcp", path: "/mcp", handler: mcpHandler({ card: false }) };
  if (code === "sep2127_missing_ai_catalog") return { protocol: "mcp", path: "/mcp", handler: mcpHandler({ catalog: false }) };
  if (code === "mcp_missing_readonly_hint") return { protocol: "mcp", path: "/mcp", handler: mcpHandler({ hints: false }) };
  return {
    protocol: "a2a",
    path: "/.well-known/agent-card.json",
    handler: (req, res) => {
      res.writeHead(404);
      res.end();
    },
  };
}

test("patches clear every measured failure on a live local server", async () => {
  assertNoSensitiveValues(buildFixBundles(), "patches");
  for (const code of FAILURE_CODES) {
    const broken = brokenFor(code);
    const beforeServer = await listen(broken.handler);
    const before = await probeTarget(
      { url: `${beforeServer.base}${broken.path}`, protocol: broken.protocol },
      PROBE,
    );
    await beforeServer.close();
    assert.ok(before.failureCodes.includes(code), `${code} before ${before.verdict} ${JSON.stringify(before.metrics)}`);
    assert.notEqual(before.verdict, "pass", code);
    if (code === "x402_header_over_6500") assert.equal(before.verdict, "warn");

    const loaded = await loadModule(expressSource(code));
    const afterServer = await listen((req, res) => loaded.mod.handle(req, res));
    let sawQa = false;
    const recording = await listen((req, res) => {
      if (req.headers["x-pilot-qa"] === "1") sawQa = true;
      assert.match(String(req.headers["user-agent"] || ""), /^neomorphic-conformance-probe\/1\.0/);
      return loaded.mod.handle(req, res);
    });
    await afterServer.close();
    const after = await probeTarget(
      { url: `${recording.base}${broken.path}`, protocol: broken.protocol },
      PROBE,
    );
    await recording.close();
    await loaded.cleanup();
    assert.equal(sawQa, true, code);
    assert.equal(after.verdict, "pass", `${code} after ${JSON.stringify(after.failureCodes)} ${JSON.stringify(after.metrics)}`);
    assert.equal(after.failureCodes.includes(code), false, code);
    assert.equal(JSON.stringify({ hash: hashTarget(after.url), metrics: after.metrics }).includes("127.0.0.1"), false);
    if (code === "mcp_missing_readonly_hint") {
      assert.ok(after.metrics.tools >= 1);
      assert.equal(after.metrics.tools_missing_hint, 0);
    }
  }
});

test("worker modules return the corrected headers", async () => {
  for (const code of FAILURE_CODES) {
    const loaded = await loadModule(workerSource(code));
    const protocol = code.startsWith("x402") || code.startsWith("cors") ? "x402" : code.startsWith("a2a") ? "a2a" : "mcp";
    const path = protocol === "x402"
      ? "/paid"
      : protocol === "a2a"
        ? "/.well-known/agent-card.json"
        : code === "sep2127_missing_ai_catalog"
          ? "/.well-known/ai-catalog.json"
          : "/mcp/server-card";
    const method = code === "mcp_missing_readonly_hint" ? "POST" : "GET";
    const body = method === "POST" ? "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\",\"params\":{}}" : undefined;
    const response = await loaded.mod.default.fetch(new Request(`http://127.0.0.1${path}`, {
      method,
      body,
      headers: body ? { "Content-Type": "application/json" } : {},
    }));
    await loaded.cleanup();
    if (protocol === "x402") {
      assert.equal(response.status, 402);
      const header = response.headers.get("payment-required");
      assert.ok(header);
      assert.ok(Buffer.byteLength(header) <= 6500);
      assert.match(response.headers.get("access-control-expose-headers"), /payment-required/i);
      const parsed = JSON.parse(Buffer.from(header, "base64").toString("utf8"));
      assert.equal(typeof parsed.extensions.bazaar, "object");
    } else if (code === "sep2127_missing_ai_catalog") {
      assert.equal(response.status, 200);
      assert.equal(response.headers.get("content-type"), "application/ai-catalog+json");
      assert.equal(response.headers.get("etag"), "\"catalog-v1\"");
      const parsed = await response.json();
      assert.equal(parsed.specVersion, "0.9");
      assert.equal(parsed.host.displayName, "Replace Me");
      assert.equal(parsed.entries[0].identifier, "urn:air:example.invalid:mcp:replace-me");
      assert.equal(parsed.entries[0].type, "application/mcp-server-card+json");
      assert.equal(parsed.entries[0].url, "https://example.invalid/mcp/server-card");
      assert.equal(Object.hasOwn(parsed.entries[0], "transport"), false);
    } else if (code === "mcp_missing_readonly_hint") {
      assert.equal(response.status, 200);
      const parsed = await response.json();
      assert.equal(parsed.result.tools[0].annotations.readOnlyHint, true);
    } else if (code === "a2a_invalid_or_missing_card") {
      assert.equal(response.status, 200);
      const parsed = await response.json();
      assert.equal(typeof parsed.name, "string");
      assert.ok(Array.isArray(parsed.skills));
    } else {
      assert.equal(response.status, 200);
      assert.equal(response.headers.get("content-type"), "application/mcp-server-card+json");
      assert.equal(response.headers.get("access-control-allow-origin"), "*");
      assert.equal(response.headers.get("etag"), "\"card-v1\"");
      const parsed = await response.json();
      assert.equal(parsed.version, "1.0.0");
      assert.equal(parsed.description, "Streamable HTTP MCP server.");
      assert.equal(Object.hasOwn(parsed, "specVersion"), false);
    }
    if (code.startsWith("sep") || code.startsWith("mcp_")) {
      const nginx = nginxSource(code);
      assert.match(nginx, /\\\\u0024schema/);
      assert.match(nginx, /add_header ETag '"catalog-v1"' always;/);
      assert.match(nginx, /add_header ETag '"card-v1"' always;/);
      assert.match(nginx, /add_header ETag '"legacy-v1"' always;/);
      assert.equal(nginx.includes("2026-12-11"), false);
      assert.equal(nginx.includes("\"transport\""), false);
    } else {
      assert.match(nginxSource(code), /PAYMENT-REQUIRED|agent-card/);
    }
  }
});

test("MPP challenge pass and fail stay read-only", async () => {
  const passServer = await listen((req, res) => {
    assert.notEqual(req.method, "POST");
    res.writeHead(402, {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Expose-Headers": "WWW-Authenticate, Payment-Receipt",
      "WWW-Authenticate": "Payment realm=\"api\"",
      "Content-Type": "application/json",
    });
    res.end("{\"error\":\"payment_required\"}");
  });
  const pass = await probeTarget({ url: `${passServer.base}/pay`, protocol: "mpp" }, PROBE);
  await passServer.close();
  assert.equal(pass.verdict, "pass");
  assert.equal(pass.metrics.www_authenticate, 1);
  const failServer = await listen((req, res) => {
    res.writeHead(402, { "Content-Type": "application/json" });
    res.end("{}");
  });
  const fail = await probeTarget({ url: `${failServer.base}/pay`, protocol: "mpp" }, PROBE);
  await failServer.close();
  assert.equal(fail.verdict, "fail");
  assert.equal(fail.metrics.www_authenticate, 0);
});
