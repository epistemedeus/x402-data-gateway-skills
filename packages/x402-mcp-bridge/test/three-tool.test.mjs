import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { createCostGuard } from "../src/cost-guard.mjs";
import { createBridgeServer } from "../src/mcp-server.mjs";
import {
  callEndpoint,
  createThreeTools,
  describeEndpoint,
  indexOpenApi,
  readBundledOpenApi,
  searchEndpoints,
} from "../src/openapi-facade.mjs";

const root = path.dirname(fileURLToPath(import.meta.url));
const bin = path.join(root, "..", "bin", "x402-mcp-3tool.mjs");
const PAYEE = `0x${"11".repeat(20)}`;
const ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";

function tempDir() {
  return mkdtempSync(path.join(tmpdir(), "x402-mcp-3tool-"));
}

function x402Header(resourceUrl) {
  return Buffer.from(JSON.stringify({
    x402Version: 2,
    resource: { url: resourceUrl, mimeType: "application/json" },
    accepts: [{
      scheme: "exact",
      network: "eip155:8453",
      asset: ASSET,
      amount: "10000",
      payTo: PAYEE,
      maxTimeoutSeconds: 60,
      extra: { name: "USD Coin", version: "2" },
    }],
  })).toString("base64");
}

function mppHeader() {
  const request = Buffer.from(JSON.stringify({
    amount: "0.00312",
    currency: "USDC",
    recipient: PAYEE,
    network: "eip155:8453",
  })).toString("base64url");
  return `Payment id="challenge-1", realm="shop.example", method="tempo", intent="charge", request="${request}"`;
}

function specFor(port) {
  return {
    openapi: "3.0.3",
    info: { title: "fixture", version: "1" },
    servers: [{ url: `http://127.0.0.1:${port}` }],
    tags: [{ name: "read" }],
    paths: {
      "/try/read": {
        get: {
          operationId: "tryRead",
          tags: ["read"],
          summary: "Keyless read",
          parameters: [{ name: "url", in: "query", required: true, schema: { type: "string" } }],
          responses: { "200": { description: "ok" } },
        },
      },
      "/read": {
        get: {
          operationId: "readPage",
          tags: ["read"],
          summary: "Paid read",
          parameters: [{ name: "url", in: "query", required: true, schema: { type: "string" } }],
          responses: { "200": { description: "ok" }, "402": { description: "pay" } },
          "x-payment-info": { price: { amount: "0.01", currency: "USD" } },
        },
      },
      "/mpp": {
        get: {
          operationId: "mppCharge",
          summary: "MPP charge",
          responses: { "402": { description: "pay" } },
        },
      },
      "/bounce": {
        get: {
          operationId: "bounce",
          summary: "Redirect away",
          responses: { "302": { description: "go" } },
        },
      },
      "/files/{name}": {
        get: {
          operationId: "readFile",
          summary: "Read a named file",
          parameters: [{ name: "name", in: "path", required: true, schema: { type: "string" } }],
          responses: { "200": { description: "ok" } },
        },
      },
    },
  };
}

function startMock(otherPort) {
  const hits = [];
  const server = createServer((req, res) => {
    const url = new URL(req.url || "/", `http://${req.headers.host || "127.0.0.1"}`);
    hits.push({
      path: url.pathname,
      payment: req.headers["payment-signature"] || req.headers["payment-authorization"] || null,
      credits: req.headers["x-credits-token"] || null,
      host: req.headers.host || null,
    });
    if (url.pathname === "/try/read") {
      const body = JSON.stringify({ ok: true, mode: "try", url: url.searchParams.get("url") });
      res.writeHead(200, { "content-type": "application/json" });
      res.end(body);
      return;
    }
    if (url.pathname === "/read") {
      if (req.headers["x-credits-token"] === "pack") {
        res.writeHead(200, { "content-type": "application/json" });
        res.end(JSON.stringify({ ok: true, mode: "credits" }));
        return;
      }
      if (req.headers["payment-signature"] === "test-signature") {
        res.writeHead(200, { "content-type": "application/json" });
        res.end(JSON.stringify({ ok: true, paid: true }));
        return;
      }
      res.writeHead(402, {
        "content-type": "application/json",
        "payment-required": x402Header(url.toString()),
      });
      res.end(JSON.stringify({ error: "payment_required" }));
      return;
    }
    if (url.pathname === "/mpp") {
      if (req.headers["payment-authorization"] === "mpp-credential") {
        res.writeHead(200, { "content-type": "application/json" });
        res.end(JSON.stringify({ ok: true, rail: "mpp" }));
        return;
      }
      res.writeHead(402, {
        "content-type": "application/json",
        "www-authenticate": mppHeader(),
      });
      res.end(JSON.stringify({ error: "payment_required" }));
      return;
    }
    if (url.pathname === "/bounce") {
      res.writeHead(302, { location: `http://127.0.0.1:${otherPort}/secret` });
      res.end();
      return;
    }
    if (url.pathname.startsWith("/files/")) {
      res.writeHead(200, { "content-type": "application/json" });
      res.end(JSON.stringify({ ok: true, path: url.pathname }));
      return;
    }
    res.writeHead(404);
    res.end();
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      resolve({
        port: server.address().port,
        hits,
        close: () => new Promise((done) => server.close(() => done())),
      });
    });
  });
}

function startTrap() {
  const hits = [];
  const server = createServer((req, res) => {
    hits.push(req.url);
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify({ leaked: true }));
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      resolve({
        port: server.address().port,
        hits,
        close: () => new Promise((done) => server.close(() => done())),
      });
    });
  });
}

function guardFor(extra = {}) {
  return createCostGuard({
    maxPerCallUsd: "1",
    maxDailyUsd: "5",
    allowHosts: ["127.0.0.1"],
    allowRecipients: [PAYEE],
    ...extra,
  });
}

function context({ pay = false, signer = null, env, guard }) {
  return {
    pay,
    signer,
    guard: guard || guardFor(),
    byteCeiling: 1048576,
    env: env || { X402_BRIDGE_HOME: tempDir() },
    timeoutMs: 5000,
  };
}

test("bundled snapshot searches and describes without a network", () => {
  const index = indexOpenApi(readBundledOpenApi(), "https://agents.samedaydesk.com/openapi.json");
  const found = searchEndpoints(index, { query: "preview", tag: "read" });
  assert.equal(found.some((item) => item.operationId === "tryRead" && item.priceHint === "free"), true);
  const described = describeEndpoint(index, { operationId: "readPage" });
  assert.equal(described.payment.priceHint, "0.05 USD");
  assert.ok(described.payment.headers.includes("X-Credits-Token"));
  assert.match(described.example.curl, /^curl -sS -X GET /);
  assert.equal(described.example.curl.includes("\u2014"), false);
});

test("call_endpoint stays on the spec host and skips the wallet for keyless and credit calls", async () => {
  const trap = await startTrap();
  const mock = await startMock(trap.port);
  const index = indexOpenApi(specFor(mock.port), `http://127.0.0.1:${mock.port}/openapi.json`);
  const signer = () => {
    throw new Error("signer_should_not_run");
  };
  try {
    const keyless = await callEndpoint(index, {
      operationId: "tryRead",
      query: { url: "https://example.com/page" },
    }, context({ signer }));
    assert.equal(keyless.isError, false);
    assert.equal(keyless.body.data.mode, "try");
    assert.equal(keyless.body.spendReceipt.mode, "keyless");
    assert.equal(keyless.body.spendReceipt.paid, false);

    const credits = await callEndpoint(index, {
      operationId: "readPage",
      query: { url: "https://example.com/page" },
      headers: { "X-Credits-Token": "pack" },
    }, context({ signer, pay: true }));
    assert.equal(credits.isError, false);
    assert.equal(credits.body.data.mode, "credits");
    assert.equal(credits.body.spendReceipt.paid, false);
    assert.equal(mock.hits.filter((hit) => hit.path === "/read" && hit.credits === "pack").length, 1);
    assert.equal(mock.hits.find((hit) => hit.credits === "pack").payment, null);

    const fromEnv = await callEndpoint(index, {
      path: "/read",
      method: "GET",
      query: { url: "https://example.com/env" },
    }, context({
      signer,
      pay: true,
      env: { X402_BRIDGE_HOME: tempDir(), SAMEDAYDESK_CREDITS_TOKEN: "pack" },
    }));
    assert.equal(fromEnv.body.data.mode, "credits");

    const dry = await callEndpoint(index, {
      operationId: "readPage",
      query: { url: "https://example.com/dry" },
      dryRun: true,
    }, context({ signer, pay: true }));
    assert.equal(dry.isError, false);
    assert.equal(dry.body.spendReceipt.mode, "dry-run");
    assert.equal(dry.body.spendReceipt.paid, false);
    assert.equal(dry.body.spendReceipt.priceUsd, "0.01");
    assert.equal(dry.body.spendReceipt.payTo, PAYEE);
    assert.equal(dry.body.spendReceipt.protocol, "x402");

    const capped = await callEndpoint(index, {
      operationId: "readPage",
      query: { url: "https://example.com/cap" },
    }, context({
      pay: true,
      signer,
      guard: guardFor({ maxPerCallUsd: "0.001" }),
    }));
    assert.equal(capped.isError, true);
    assert.equal(capped.body.error, "per_call_cap");
    assert.equal(mock.hits.filter((hit) => hit.path === "/read" && hit.payment).length, 0);

    const deniedPayee = await callEndpoint(index, {
      operationId: "readPage",
      query: { url: "https://example.com/payee" },
    }, context({
      pay: true,
      signer,
      guard: guardFor({ allowRecipients: [`0x${"33".repeat(20)}`] }),
    }));
    assert.equal(deniedPayee.body.error, "recipient_denied");

    const hostHeader = await callEndpoint(index, {
      operationId: "tryRead",
      query: { url: "https://example.com/page" },
      headers: { Host: "169.254.169.254" },
    }, context({ signer }));
    assert.equal(hostHeader.body.error, "header_rejected");

    const escaped = await callEndpoint(index, {
      operationId: "readFile",
      query: { name: "../secret" },
    }, context({ signer }));
    assert.equal(escaped.body.error, "path_escape");

    const unknown = await callEndpoint(index, { path: "/admin", method: "GET" }, context({ signer }));
    assert.equal(unknown.body.error, "unknown_operation");

    const extraQuery = await callEndpoint(index, {
      operationId: "tryRead",
      query: { url: "https://example.com", next: "http://evil.test" },
    }, context({ signer }));
    assert.equal(extraQuery.body.error, "unknown_query");

    const redirect = await callEndpoint(index, { operationId: "bounce" }, context({ signer }));
    assert.equal(redirect.body.error, "redirect_blocked");
    assert.equal(trap.hits.length, 0);
    assert.equal(mock.hits.some((hit) => hit.path === "/files/../secret" || hit.path.includes("secret")), false);
  } finally {
    await mock.close();
    await trap.close();
  }
});

test("paid x402 and MPP calls sign only after the guard reserves", async () => {
  const trap = await startTrap();
  const mock = await startMock(trap.port);
  const index = indexOpenApi(specFor(mock.port));
  let calls = [];
  const signer = async (quote) => {
    calls.push(quote.protocol);
    if (quote.protocol === "mpp") return { headers: { "Payment-Authorization": "mpp-credential" } };
    return { headers: { "PAYMENT-SIGNATURE": "test-signature" } };
  };
  const ctx = context({ pay: true, signer, guard: guardFor({ maxSessionUsd: "0.02" }) });
  try {
    const paid = await callEndpoint(index, {
      operationId: "readPage",
      query: { url: "https://example.com/paid" },
    }, ctx);
    assert.equal(paid.isError, false);
    assert.equal(paid.body.data.paid, true);
    assert.equal(paid.body.spendReceipt.mode, "settled");
    assert.equal(paid.body.spendReceipt.paid, true);
    assert.equal(calls.at(-1), "x402");

    const mpp = await callEndpoint(index, { operationId: "mppCharge" }, ctx);
    assert.equal(mpp.isError, false);
    assert.equal(mpp.body.data.rail, "mpp");
    assert.equal(mpp.body.spendReceipt.protocol, "mpp");
    assert.equal(mpp.body.spendReceipt.priceUsd, "0.00312");
    assert.deepEqual(calls, ["x402", "mpp"]);

    const again = await callEndpoint(index, {
      operationId: "readPage",
      query: { url: "https://example.com/again" },
    }, ctx);
    assert.equal(again.body.error, "session_cap");
    assert.deepEqual(calls, ["x402", "mpp"]);
    const paidHits = mock.hits.filter((hit) => hit.path === "/read");
    assert.equal(paidHits[0].payment, null);
    assert.equal(paidHits.some((hit) => hit.payment === "test-signature"), true);
  } finally {
    await mock.close();
    await trap.close();
  }
});

test("the official MCP client sees exactly three tools over an in-memory transport", async () => {
  const trap = await startTrap();
  const mock = await startMock(trap.port);
  const index = indexOpenApi(specFor(mock.port));
  const server = createBridgeServer({
    name: "x402-mcp-3tool",
    version: "0.2.0",
    tools: createThreeTools(index),
    ctx: context({}),
    instructions: "Three tools.",
  });
  const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
  await server.connect(serverTransport);
  const client = new Client({ name: "test", version: "0" });
  try {
    await client.connect(clientTransport);
    const listed = await client.listTools();
    assert.deepEqual(listed.tools.map((tool) => tool.name).sort(), [
      "call_endpoint",
      "describe_endpoint",
      "search_endpoints",
    ]);
    const searched = await client.callTool({
      name: "search_endpoints",
      arguments: { query: "keyless", method: "GET", tag: "read", limit: 5 },
    });
    const rows = JSON.parse(searched.content[0].text);
    assert.equal(rows.length, 1);
    assert.equal(rows[0].operationId, "tryRead");
    const described = await client.callTool({
      name: "describe_endpoint",
      arguments: { operationId: "tryRead" },
    });
    const detail = JSON.parse(described.content[0].text);
    assert.equal(detail.payment.mode, "keyless");
    const called = await client.callTool({
      name: "call_endpoint",
      arguments: { operationId: "tryRead", query: { url: "https://example.com/a" } },
    });
    const body = JSON.parse(called.content[0].text);
    assert.equal(body.spendReceipt.mode, "keyless");
    assert.equal(body.data.ok, true);
  } finally {
    await client.close();
    await server.close();
    await mock.close();
    await trap.close();
  }
});

function spawnTool(args, env) {
  const child = spawn(process.execPath, [bin, ...args], {
    env: { ...process.env, X402_SIGNER_FILE: "", X402_SIGNER_CMD: "", SAMEDAYDESK_CREDITS_TOKEN: "", ...env },
    stdio: ["pipe", "pipe", "pipe"],
  });
  let stdout = "";
  let stderr = "";
  const waiters = [];
  child.stdout.on("data", (chunk) => {
    stdout += chunk.toString("utf8");
    let index = stdout.indexOf("\n");
    while (index >= 0) {
      const line = stdout.slice(0, index);
      stdout = stdout.slice(index + 1);
      index = stdout.indexOf("\n");
      if (!line.trim()) continue;
      const message = JSON.parse(line);
      const waiter = waiters.find((item) => item.id === message.id);
      if (!waiter) continue;
      waiters.splice(waiters.indexOf(waiter), 1);
      clearTimeout(waiter.timer);
      waiter.resolve(message);
    }
  });
  child.stderr.on("data", (chunk) => {
    stderr += chunk.toString("utf8");
  });
  child.on("exit", (code) => {
    for (const waiter of waiters.splice(0)) {
      clearTimeout(waiter.timer);
      waiter.reject(new Error(`3tool exited ${code}\n${stderr}`));
    }
  });
  let next = 1;
  return {
    stderr: () => stderr,
    request(method, params) {
      const id = next;
      next += 1;
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error(`timeout ${method}\n${stderr}`)), 10000);
        waiters.push({ id, resolve, reject, timer });
        child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`);
      });
    },
    async close() {
      child.kill();
      await new Promise((resolve) => child.once("exit", resolve));
    },
  };
}

test("stdio x402-mcp-3tool lists exactly the three facade tools", async () => {
  const trap = await startTrap();
  const mock = await startMock(trap.port);
  const home = tempDir();
  const specFile = path.join(home, "openapi.json");
  writeFileSync(specFile, JSON.stringify(specFor(mock.port)));
  const bridge = spawnTool([
    "--openapi", specFile,
    "--dry-run",
    "--allow-hosts", "127.0.0.1",
  ], { X402_BRIDGE_HOME: home });
  try {
    const init = await bridge.request("initialize", {
      protocolVersion: "2025-06-18",
      capabilities: {},
      clientInfo: { name: "smoke", version: "0" },
    });
    assert.equal(init.result.protocolVersion, "2025-06-18");
    assert.equal(init.result.serverInfo.name, "x402-mcp-3tool");
    const listed = await bridge.request("tools/list", {});
    assert.deepEqual(listed.result.tools.map((tool) => tool.name).sort(), [
      "call_endpoint",
      "describe_endpoint",
      "search_endpoints",
    ]);
    const called = await bridge.request("tools/call", {
      name: "search_endpoints",
      arguments: { query: "Paid" },
    });
    const rows = JSON.parse(called.result.content[0].text);
    assert.equal(rows.some((row) => row.operationId === "readPage"), true);
    assert.equal(rows.every((row) => ["tryRead", "readPage", "mppCharge", "bounce", "readFile"].includes(row.operationId) || row.summary), true);
  } finally {
    await bridge.close();
    await mock.close();
    await trap.close();
  }
});

test("the readme opens with two commands and one streamable HTTP config", () => {
  const readme = readFileSync(path.join(root, "..", "README.md"), "utf8");
  const top = readme.split("## 60 second quickstart")[0];
  assert.equal(top.includes("\u2014"), false);
  assert.equal(top.includes("\u2013"), false);
  assert.match(top, /npx -y mcp-remote https:\/\/agents\.samedaydesk\.com\/mcp/);
  assert.match(top, /npx -y @neomorphic\/x402-mcp-bridge --mode 3tool/);
  assert.match(top, /"type": "streamable-http"/);
  assert.equal(top.split("```json").length, 2);
  assert.equal(top.split("```bash").length, 2);
});
