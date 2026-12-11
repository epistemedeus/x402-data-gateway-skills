import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { PRESETS, toolsFromDocument } from "../src/catalog.mjs";
import { createContractCache } from "../src/contract-cache.mjs";
import { createCostGuard } from "../src/cost-guard.mjs";
import {
  displayPaths,
  installConfig,
  resolvedClaudePath,
  resolvedCursorPath,
  serverEntry,
  windowsPowershell,
} from "../src/ide-installer.mjs";
import {
  HEADER_BUDGET_BYTES,
  appendReceipt,
  parseMppAuthenticate,
  parseX402Required,
  receiptPath,
} from "../src/quote-parser.mjs";

const root = path.dirname(fileURLToPath(import.meta.url));
const bin = path.join(root, "..", "bin", "x402-mcp-bridge.mjs");
const PAYEE = `0x${"11".repeat(20)}`;
const ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";

function tempDir() {
  return mkdtempSync(path.join(tmpdir(), "x402-mcp-bridge-"));
}

function challengeHeader(resourceUrl) {
  const payload = {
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
  };
  return Buffer.from(JSON.stringify(payload)).toString("base64");
}

function catalogDocument(port) {
  const paid = `http://127.0.0.1:${port}/paid`;
  return {
    x402Version: 2,
    items: [{
      resource: {
        url: paid,
        routeTemplate: "/paid",
        description: "Mock paid echo",
        mimeType: "application/json",
      },
      type: "http",
      identity: { id: "echo", price: "10000" },
      request: {
        method: "GET",
        url: paid,
        schema: {
          type: "object",
          properties: {
            queryParams: {
              type: "object",
              properties: { q: { type: "string" } },
              required: ["q"],
            },
          },
        },
      },
      accepts: [{
        scheme: "exact",
        network: "eip155:8453",
        asset: ASSET,
        amount: "10000",
        payTo: PAYEE,
        maxTimeoutSeconds: 60,
        extra: { name: "USD Coin", version: "2" },
      }],
    }],
  };
}

function startMock() {
  const hits = [];
  const server = createServer((req, res) => {
    const url = new URL(req.url || "/", "http://127.0.0.1");
    hits.push({
      path: url.pathname,
      payment: req.headers["payment-signature"] || null,
    });
    if (url.pathname === "/catalog") {
      const body = JSON.stringify(catalogDocument(server.address().port));
      res.writeHead(200, { "content-type": "application/json", "content-length": Buffer.byteLength(body) });
      res.end(body);
      return;
    }
    if (url.pathname === "/paid") {
      if (!req.headers["payment-signature"]) {
        const header = challengeHeader(url.toString());
        const body = JSON.stringify({ error: "payment_required" });
        res.writeHead(402, {
          "content-type": "application/json",
          "payment-required": header,
          "content-length": Buffer.byteLength(body),
        });
        res.end(body);
        return;
      }
      const body = JSON.stringify({ ok: true, q: url.searchParams.get("q") });
      res.writeHead(200, {
        "content-type": "application/json",
        "content-length": Buffer.byteLength(body),
      });
      res.end(body);
      return;
    }
    res.writeHead(404);
    res.end();
  });
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({
        port,
        hits,
        catalogUrl: `http://127.0.0.1:${port}/catalog`,
        close: () => new Promise((done) => server.close(() => done())),
      });
    });
  });
}

function spawnBridge(args, env) {
  const child = spawn(process.execPath, [bin, ...args], {
    env: { ...process.env, X402_SIGNER_FILE: "", X402_SIGNER_CMD: "", ...env },
    stdio: ["pipe", "pipe", "pipe"],
  });
  let stdout = "";
  let stderr = "";
  const waiters = [];
  function rejectAll(error) {
    for (const waiter of waiters.splice(0)) {
      clearTimeout(waiter.timer);
      waiter.reject(error);
    }
  }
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
    rejectAll(new Error(`bridge exited ${code}\n${stderr}`));
  });
  let next = 1;
  function request(method, params) {
    const id = next;
    next += 1;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(`timeout ${method}\n${stderr}`)), 10000);
      waiters.push({ id, resolve, reject, timer });
      child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`);
    });
  }
  return {
    request,
    stderr: () => stderr,
    child,
    async close() {
      child.kill();
      await new Promise((resolve) => child.once("exit", resolve));
    },
  };
}

function writeSigner(dir) {
  const countFile = path.join(dir, "signer-count.txt");
  const signerFile = path.join(dir, "signer.mjs");
  writeFileSync(signerFile, `import { writeFileSync } from "node:fs";
export async function signPayment(quote) {
  writeFileSync(${JSON.stringify(countFile)}, "called");
  if (!quote || !quote.offer || !quote.offer.payTo) throw new Error("missing offer");
  return { headers: { "PAYMENT-SIGNATURE": "test-signature" } };
}
`);
  return { countFile, signerFile };
}

test("quote parser reads x402 and MPP challenges inside the byte budget", () => {
  const parsed = parseX402Required(challengeHeader("https://example.com/paid"));
  assert.equal(parsed.ok, true);
  assert.equal(parsed.protocol, "x402");
  assert.equal(parsed.offer.asset, ASSET);
  assert.equal(parsed.offer.network, "eip155:8453");
  assert.equal(parsed.offer.amount, "10000");
  assert.equal(parsed.offer.priceUsd, "0.01");
  assert.equal(parsed.offer.payTo, PAYEE);
  assert.ok(parsed.bytes <= HEADER_BUDGET_BYTES);

  const oversized = parseX402Required("A".repeat(HEADER_BUDGET_BYTES + 1));
  assert.equal(oversized.ok, false);
  assert.equal(oversized.reason, "header_budget");

  const request = Buffer.from(JSON.stringify({
    amount: "0.00312",
    currency: "USDC",
    recipient: PAYEE,
    network: "eip155:8453",
  })).toString("base64url");
  const mpp = parseMppAuthenticate(
    `Payment id="challenge-1", realm="shop.example", method="tempo", intent="charge", request="${request}"`,
  );
  assert.equal(mpp.ok, true);
  assert.equal(mpp.protocol, "mpp");
  assert.equal(mpp.method, "tempo");
  assert.equal(mpp.offer.priceUsd, "0.00312");
  assert.equal(mpp.offer.payTo, PAYEE);
  assert.equal(mpp.offer.network, "eip155:8453");

  const dir = tempDir();
  const saved = appendReceipt({
    outcome: "quoted",
    tool: "echo",
    priceUsd: "0.01",
    payTo: PAYEE,
    signature: "secret-value",
  }, { X402_BRIDGE_HOME: dir });
  assert.equal(saved.signature, undefined);
  const lines = readFileSync(receiptPath({ X402_BRIDGE_HOME: dir }), "utf8");
  assert.equal(lines.includes("secret-value"), false);
  assert.equal(lines.includes(PAYEE), true);
  assert.equal(lines.includes("echo"), true);
});

test("cost guard reserves atomically and rejects per-call and daily caps", () => {
  const perCall = createCostGuard({ maxPerCallUsd: "0.01", maxDailyUsd: "1", allowHosts: ["ok.test"] });
  const denied = perCall.reserve({ amountUsdMicros: 20_000n, host: "ok.test" });
  assert.equal(denied.ok, false);
  assert.equal(denied.reason, "per_call_cap");
  assert.equal(perCall.snapshot().reservedUsd, "0");

  const blockedHost = perCall.reserve({ amountUsdMicros: 1_000n, host: "other.test" });
  assert.equal(blockedHost.ok, false);
  assert.equal(blockedHost.reason, "host_denied");

  const daily = createCostGuard({ maxPerCallUsd: "1", maxDailyUsd: "1", allowHosts: ["ok.test"] });
  const results = [];
  for (let index = 0; index < 5; index += 1) {
    results.push(daily.reserve({ amountUsdMicros: 300_000n, host: "ok.test" }));
  }
  assert.deepEqual(results.map((item) => item.ok), [true, true, true, false, false]);
  assert.equal(results[3].reason, "daily_cap");
  assert.equal(daily.snapshot().reservedUsd, "0.9");
  daily.release(results[0].id);
  const afterRelease = daily.reserve({ amountUsdMicros: 300_000n, host: "ok.test" });
  assert.equal(afterRelease.ok, true);

  const dir = tempDir();
  const first = createCostGuard({ maxDailyUsd: "1", directory: dir, allowHosts: ["ok.test"] });
  const held = first.reserve({ amountUsdMicros: 10_000n, host: "ok.test" });
  assert.equal(first.commit(held.id).ok, true);
  const second = createCostGuard({ maxDailyUsd: "1", directory: dir, allowHosts: ["ok.test"] });
  assert.equal(second.snapshot().settledUsd, "0.01");
});

test("contract cache clones bytes and misses on schema digest", () => {
  const dir = tempDir();
  const cache = createContractCache({ directory: dir });
  const base = {
    url: "https://example.com/paid?q=one",
    schemaDigest: "a".repeat(64),
    mediaType: "application/json",
    byteCeiling: 1000,
  };
  const original = Buffer.from("{\"ok\":true}");
  assert.equal(cache.set(base, original).ok, true);
  original[0] = 0x58;
  const first = cache.get(base);
  assert.equal(Buffer.from(first.bytes).toString("utf8"), "{\"ok\":true}");
  first.bytes[0] = 0x59;
  const second = cache.get(base);
  assert.equal(second.bytes[0], Buffer.from("{")[0]);
  assert.notEqual(first.bytes, second.bytes);

  const miss = cache.get({ ...base, schemaDigest: "b".repeat(64) });
  assert.equal(miss, null);
  const tooBig = cache.set({ ...base, schemaDigest: "c".repeat(64), byteCeiling: 2 }, Buffer.from("abcd"));
  assert.equal(tooBig.ok, false);

  const reopened = createContractCache({ directory: dir });
  const fromDisk = reopened.get(base);
  assert.equal(Buffer.from(fromDisk.bytes).toString("utf8"), "{\"ok\":true}");
});

test("installer writes Windows, macOS, and Cursor config", () => {
  assert.equal(displayPaths().windows, "%APPDATA%\\Claude\\claude_desktop_config.json");
  assert.equal(displayPaths().macos, "~/Library/Application Support/Claude/claude_desktop_config.json");
  assert.equal(displayPaths().cursor, ".cursor/mcp.json");
  assert.equal(
    resolvedClaudePath({ platform: "win32", appData: "C:\\Users\\me\\AppData\\Roaming", home: "" }),
    "C:\\Users\\me\\AppData\\Roaming\\Claude\\claude_desktop_config.json",
  );
  assert.equal(
    resolvedClaudePath({ platform: "darwin", home: "/Users/me", appData: "" }),
    "/Users/me/Library/Application Support/Claude/claude_desktop_config.json",
  );

  const entry = serverEntry({ command: "node", args: [bin, "--preset", "samedaydesk"] });
  const script = windowsPowershell(entry);
  assert.match(script, /\$env:APPDATA/);
  assert.match(script, /claude_desktop_config\.json/);
  const literal = script.match(/\$entryJson = @'\r?\n([\s\S]*?)\r?\n'@/);
  assert.ok(literal);
  assert.equal(JSON.parse(literal[1]).args[1], "--preset");

  const dir = tempDir();
  const claudeFile = path.join(dir, "claude_desktop_config.json");
  writeFileSync(claudeFile, JSON.stringify({ mcpServers: { other: { command: "other" } } }));
  installConfig(claudeFile, entry);
  const claude = JSON.parse(readFileSync(claudeFile, "utf8"));
  assert.equal(claude.mcpServers.other.command, "other");
  assert.equal(claude.mcpServers["x402-mcp-bridge"].command, "node");
  assert.equal(claude.mcpServers["x402-mcp-bridge"].args[1], "--preset");

  const cursorFile = resolvedCursorPath(dir);
  installConfig(cursorFile, entry);
  const cursor = JSON.parse(readFileSync(cursorFile, "utf8"));
  assert.equal(cursor.mcpServers["x402-mcp-bridge"].args.at(-1), "samedaydesk");
  assert.equal(path.basename(path.dirname(cursorFile)), ".cursor");
});

test("catalog presets and document parsers", () => {
  assert.deepEqual(PRESETS.samedaydesk, [
    "https://agents.samedaydesk.com/.well-known/x402",
    "https://agents.samedaydesk.com/openapi.json",
  ]);
  assert.deepEqual(PRESETS.neomorphic, [
    "https://api.neomorphic.io/commons/mcp",
    "https://neomorphic.io/api/lab/v1/fix-bundles",
  ]);
  const openapi = toolsFromDocument({
    openapi: "3.1.0",
    paths: {
      "/free": { get: { operationId: "freeOne", responses: { "200": { description: "ok" } } } },
      "/paid": {
        get: {
          operationId: "paidOne",
          parameters: [{ name: "q", in: "query", required: true, schema: { type: "string" } }],
          responses: { "200": { description: "ok" }, "402": { description: "pay" } },
          "x-payment-info": { price: { amount: "0.01", currency: "USD", mode: "fixed" } },
        },
      },
    },
  }, "https://example.com/openapi.json");
  assert.deepEqual(openapi.map((tool) => tool.name), ["paidOne"]);
  assert.equal(openapi[0].priceUsd, "0.01");
  assert.equal(openapi[0].inputSchema.properties.q.type, "string");

  const bundles = toolsFromDocument({
    bundles: [{ id: "header-budget", title: "Shrink header", summary: "Keep the header small." }],
  }, "https://example.com/fix-bundles");
  assert.equal(bundles[0].transport, "local");
  assert.equal(bundles[0].name, "header-budget");
});

test("stdio dry-run previews a quote and paid mode settles through the signer", async () => {
  const mock = await startMock();
  const home = tempDir();
  const bridge = spawnBridge([
    "--preset", "custom",
    "--catalog", mock.catalogUrl,
    "--dry-run",
    "--allow-hosts", "127.0.0.1",
  ], { X402_BRIDGE_HOME: home });
  try {
    const init = await bridge.request("initialize", {
      protocolVersion: "2025-06-18",
      capabilities: {},
      clientInfo: { name: "test", version: "0" },
    });
    assert.equal(init.result.protocolVersion, "2025-06-18");
    assert.equal(init.result.serverInfo.name, "x402-mcp-bridge");
    const listed = await bridge.request("tools/list", {});
    assert.equal(listed.result.tools.some((tool) => tool.name === "echo"), true);
    const call = await bridge.request("tools/call", { name: "echo", arguments: { q: "one" } });
    assert.equal(call.result.isError, false);
    const preview = JSON.parse(call.result.content[0].text);
    assert.equal(preview.mode, "dry-run");
    assert.equal(preview.paid, false);
    assert.equal(preview.quote.priceUsd, "0.01");
    assert.equal(preview.quote.payTo, PAYEE);
    assert.equal(preview.quote.asset, ASSET);
    assert.equal(preview.quote.network, "eip155:8453");
    assert.equal(preview.guard.ok, true);
    assert.equal(mock.hits.filter((hit) => hit.path === "/paid").length, 1);
    assert.equal(mock.hits.find((hit) => hit.path === "/paid").payment, null);
  } finally {
    await bridge.close();
    await mock.close();
  }
});

test("paid settlement uses the signer only after the cap allows it", async () => {
  const mock = await startMock();
  const home = tempDir();
  const signer = writeSigner(home);
  const bridge = spawnBridge([
    "--preset", "custom",
    "--catalog", mock.catalogUrl,
    "--pay",
    "--max-per-call-usd", "1",
    "--max-daily-usd", "1",
    "--allow-hosts", "127.0.0.1",
  ], { X402_BRIDGE_HOME: home, X402_SIGNER_FILE: signer.signerFile });
  try {
    await bridge.request("initialize", {
      protocolVersion: "2025-03-26",
      capabilities: {},
      clientInfo: { name: "test", version: "0" },
    });
    const call = await bridge.request("tools/call", { name: "echo", arguments: { q: "one" } });
    assert.equal(call.result.isError, false);
    assert.deepEqual(JSON.parse(call.result.content[0].text), { ok: true, q: "one" });
    const paidHits = mock.hits.filter((hit) => hit.path === "/paid");
    assert.equal(paidHits.length, 2);
    assert.equal(paidHits[0].payment, null);
    assert.equal(paidHits[1].payment, "test-signature");
    assert.equal(readFileSync(signer.countFile, "utf8"), "called");
    const again = await bridge.request("tools/call", { name: "echo", arguments: { q: "one" } });
    assert.equal(again.result.isError, false);
    assert.deepEqual(JSON.parse(again.result.content[0].text), { ok: true, q: "one" });
    assert.equal(mock.hits.filter((hit) => hit.path === "/paid").length, 2);
    const receipts = readFileSync(path.join(home, "receipts.ndjson"), "utf8");
    assert.equal(receipts.includes("test-signature"), false);
    assert.equal(receipts.includes("\"outcome\":\"settled\""), true);
    assert.equal(receipts.includes("\"outcome\":\"cached\""), true);
  } finally {
    await bridge.close();
    await mock.close();
  }
});

test("a cap rejection does not call the signer or attach a payment header", async () => {
  const mock = await startMock();
  const home = tempDir();
  const signer = writeSigner(home);
  const bridge = spawnBridge([
    "--preset", "custom",
    "--catalog", mock.catalogUrl,
    "--pay",
    "--max-per-call-usd", "0.001",
    "--allow-hosts", "127.0.0.1",
  ], { X402_BRIDGE_HOME: home, X402_SIGNER_FILE: signer.signerFile });
  try {
    await bridge.request("initialize", {
      protocolVersion: "2025-06-18",
      capabilities: {},
      clientInfo: { name: "test", version: "0" },
    });
    const call = await bridge.request("tools/call", { name: "echo", arguments: { q: "over" } });
    assert.equal(call.result.isError, true);
    const body = JSON.parse(call.result.content[0].text);
    assert.equal(body.error, "per_call_cap");
    assert.equal(mock.hits.filter((hit) => hit.path === "/paid").length, 1);
    assert.equal(mock.hits.find((hit) => hit.path === "/paid").payment, null);
    assert.equal(existsSync(signer.countFile), false);
  } finally {
    await bridge.close();
    await mock.close();
  }
});

test("http transport answers initialize and tools/list", async () => {
  const mock = await startMock();
  const home = tempDir();
  const bridge = spawnBridge([
    "--preset", "custom",
    "--catalog", mock.catalogUrl,
    "--dry-run",
    "--http", "0",
  ], { X402_BRIDGE_HOME: home });
  try {
    const port = await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(bridge.stderr() || "no listener")), 10000);
      const poll = setInterval(() => {
        const match = bridge.stderr().match(/listening (\d+)/);
        if (!match) return;
        clearInterval(poll);
        clearTimeout(timer);
        resolve(Number(match[1]));
      }, 20);
    });
    const initRes = await fetch(`http://127.0.0.1:${port}/mcp`, {
      method: "POST",
      headers: {
        accept: "application/json, text/event-stream",
        "content-type": "application/json",
      },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 1,
        method: "initialize",
        params: {
          protocolVersion: "2025-06-18",
          capabilities: {},
          clientInfo: { name: "test", version: "0" },
        },
      }),
    });
    assert.equal(initRes.status, 200);
    const session = initRes.headers.get("mcp-session-id");
    assert.ok(session);
    const initBody = await initRes.json();
    assert.equal(initBody.result.serverInfo.name, "x402-mcp-bridge");
    const listRes = await fetch(`http://127.0.0.1:${port}/mcp`, {
      method: "POST",
      headers: {
        accept: "application/json, text/event-stream",
        "content-type": "application/json",
        "mcp-session-id": session,
      },
      body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} }),
    });
    const listed = await listRes.json();
    assert.equal(listed.result.tools.some((tool) => tool.name === "echo"), true);
    const sse = await fetch(`http://127.0.0.1:${port}/mcp`, {
      method: "POST",
      headers: {
        accept: "text/event-stream",
        "content-type": "application/json",
        "mcp-session-id": session,
      },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 3,
        method: "ping",
        params: {},
      }),
    });
    assert.match(sse.headers.get("content-type") || "", /text\/event-stream/);
    assert.match(await sse.text(), /event: message/);
  } finally {
    await bridge.close();
    await mock.close();
  }
});

test("private keys are refused on the command line", async () => {
  const secret = `0x${"ab".repeat(32)}`;
  const child = spawn(process.execPath, [bin, "--private-key", secret], { stdio: ["ignore", "pipe", "pipe"] });
  let stderr = "";
  child.stderr.on("data", (chunk) => {
    stderr += chunk.toString("utf8");
  });
  const code = await new Promise((resolve) => child.once("exit", resolve));
  assert.equal(code, 2);
  assert.equal(stderr.includes(secret), false);
  assert.match(stderr, /private key/i);
});
