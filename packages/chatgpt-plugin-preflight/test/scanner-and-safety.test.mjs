import assert from "node:assert/strict";
import http from "node:http";
import test from "node:test";
import { auditTools } from "../src/safety-annotations.mjs";
import { SARIF_RULES, toSarif } from "../src/sarif.mjs";
import { checkManifest } from "../src/index.mjs";
import {
  assessAddress,
  parseRpc,
  readAiCatalog,
  readServerCard,
  scanRemote,
} from "../src/scanner-preflight.mjs";

const goodTool = {
  name: "search_docs",
  description: "Search public docs",
  inputSchema: { type: "object", properties: { q: { type: "string" } }, additionalProperties: false },
  annotations: {
    readOnlyHint: true,
    destructiveHint: false,
    idempotentHint: true,
    openWorldHint: true,
  },
};

function catalog(version, displayName) {
  const entry = {
    identifier: "urn:air:sample:mcp:tools",
    type: "application/mcp-server-card+json",
    url: "https://REMOTE_HOST/.well-known/mcp/server-card.json",
  };
  if (displayName) entry.displayName = displayName;
  return {
    specVersion: version,
    host: { displayName: "Sample" },
    entries: [entry],
  };
}

function card(specVersion) {
  const doc = {
    serverInfo: { name: "Sample", version: "1.0.0" },
    protocolVersion: "2025-06-18",
    transport: { type: "streamable-http", endpoint: "/mcp" },
  };
  if (specVersion) doc.specVersion = specVersion;
  return doc;
}

function listen(handler) {
  const hits = [];
  const server = http.createServer((req, res) => {
    const hit = { method: req.method, url: req.url, qa: req.headers["x-pilot-qa"], body: "" };
    hits.push(hit);
    const chunks = [];
    req.on("error", () => {});
    res.on("error", () => {});
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => {
      hit.body = Buffer.concat(chunks).toString("utf8");
      try {
        handler(req, res, hit);
      } catch {
        res.writeHead(500);
        res.end();
      }
    });
  });
  server.on("clientError", (_error, socket) => socket.destroy());
  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      resolve({
        server,
        hits,
        url: `http://127.0.0.1:${port}/mcp`,
        close: () => new Promise((done) => {
          server.closeAllConnections?.();
          server.close(() => done());
        }),
      });
    });
  });
}

const cors = {
  "access-control-allow-origin": "*",
  "access-control-allow-methods": "GET, HEAD, POST, OPTIONS",
  "access-control-allow-headers": "content-type, accept, mcp-protocol-version",
};

function mcpHandler({ tools, catalogDoc, cardDoc, redirect }) {
  return (req, res, hit) => {
    if (redirect) {
      res.writeHead(302, { location: "/secret" });
      res.end();
      return;
    }
    if (req.url.startsWith("/.well-known/ai-catalog.json")) {
      res.writeHead(200, { ...cors, "content-type": "application/json" });
      res.end(JSON.stringify(catalogDoc));
      return;
    }
    if (req.url.startsWith("/.well-known/mcp/server-card.json")) {
      res.writeHead(200, { ...cors, "content-type": "application/mcp-server-card+json" });
      res.end(JSON.stringify(cardDoc));
      return;
    }
    if (req.method === "OPTIONS") {
      res.writeHead(204, cors);
      res.end();
      return;
    }
    if (req.method === "HEAD") {
      res.writeHead(200, { ...cors, "content-type": "application/json" });
      res.end();
      return;
    }
    if (req.method === "GET") {
      res.writeHead(200, { ...cors, "content-type": "application/json" });
      res.end(JSON.stringify({ ok: true }));
      return;
    }
    const message = JSON.parse(hit.body || "{}");
    if (message.method === "initialize") {
      res.writeHead(200, { ...cors, "content-type": "application/json" });
      res.end(JSON.stringify({
        jsonrpc: "2.0",
        id: message.id,
        result: {
          protocolVersion: "2025-06-18",
          capabilities: { tools: {} },
          serverInfo: { name: "Sample", version: "1.0.0" },
        },
      }));
      return;
    }
    if (message.method === "tools/list") {
      res.writeHead(200, { ...cors, "content-type": "application/json" });
      res.end(JSON.stringify({ jsonrpc: "2.0", id: message.id, result: { tools } }));
      return;
    }
    res.writeHead(400, { "content-type": "application/json" });
    res.end(JSON.stringify({ jsonrpc: "2.0", id: message.id ?? null, error: { code: -32601, message: "method not found" } }));
  };
}

async function scanCase(handler) {
  const started = await listen(handler);
  try {
    const report = await scanRemote(started.url, { testMode: true, timeoutMs: 2000, supplementalTimeoutMs: 2000 });
    return { report, hits: started.hits };
  } finally {
    await started.close();
  }
}

test("parseRpc reads JSON and event-stream payloads", () => {
  assert.equal(parseRpc('{"jsonrpc":"2.0","id":1,"result":{"ok":true}}').result.ok, true);
  const sse = 'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-06-18"}}\n\n';
  assert.equal(parseRpc(sse).result.protocolVersion, "2025-06-18");
});

test("AI catalog 0.9 and 1.0 are accepted and entry displayName is optional", () => {
  for (const version of ["0.9", "1.0"]) {
    const read = readAiCatalog(catalog(version));
    assert.equal(read.accepted, true, version);
    assert.equal(read.catalog_spec_version, version);
    assert.equal(Object.hasOwn(catalog(version).entries[0], "displayName"), false);
  }
  const named = readAiCatalog(catalog("0.9", "Sample tools"));
  assert.equal(named.accepted, true);
  const bad = readAiCatalog({ specVersion: "0.8", entries: [] });
  assert.equal(bad.accepted, false);
  assert.equal(bad.catalog_spec_version, "other");
  const both = readAiCatalog({
    specVersion: "1.0",
    entries: [{ identifier: "urn:air:sample:mcp:tools", type: "application/mcp-server-card+json", url: "https://REMOTE_HOST/a", data: { name: "x" } }],
  });
  assert.equal(both.findings.some((item) => item.reason === "xor_url_data"), true);
  assert.equal(readServerCard(card()).accepted, true);
  assert.equal(readServerCard(card()).has_spec_version, false);
  assert.equal(readServerCard(card("1.0")).accepted, false);
  assert.equal(readServerCard(card("1.0")).has_spec_version, true);
});

test("local MCP server passes, and missing or contradictory hints fail", async () => {
  const passing = await scanCase(mcpHandler({ tools: [goodTool], catalogDoc: catalog("0.9"), cardDoc: card() }));
  assert.equal(passing.report.ok, true, JSON.stringify(passing.report.findings));
  assert.equal(passing.report.outcome, "checked");
  assert.equal(passing.report.catalog_spec_version, "0.9");
  assert.equal(passing.report.server_card_accepted, true);
  assert.equal(passing.report.server_card_has_spec_version, false);
  assert.equal(passing.report.initialize_ok, true);
  assert.equal(passing.report.tools_list_ok, true);
  const methods = new Set(passing.hits.map((hit) => hit.method));
  for (const method of ["GET", "HEAD", "OPTIONS", "POST"]) assert.equal(methods.has(method), true, method);
  assert.equal(passing.hits.every((hit) => hit.qa === "1"), true);
  const postMethods = passing.hits.filter((hit) => hit.method === "POST").map((hit) => JSON.parse(hit.body).method);
  assert.deepEqual(postMethods.sort(), ["initialize", "tools/list"]);

  const current = await scanCase(mcpHandler({ tools: [goodTool], catalogDoc: catalog("1.0"), cardDoc: card() }));
  assert.equal(current.report.ok, true, JSON.stringify(current.report.findings));
  assert.equal(current.report.catalog_spec_version, "1.0");

  const badCard = await scanCase(mcpHandler({ tools: [goodTool], catalogDoc: catalog("0.9"), cardDoc: card("1.0") }));
  assert.equal(badCard.report.server_card_has_spec_version, true);
  assert.equal(badCard.report.server_card_accepted, false);
  assert.equal(badCard.report.findings.some((item) => item.code === "sep2127_reader"), true);

  const missing = { ...goodTool, annotations: { destructiveHint: false, idempotentHint: true, openWorldHint: false } };
  const missingReport = await scanCase(mcpHandler({ tools: [missing], catalogDoc: catalog("0.9"), cardDoc: card() }));
  assert.equal(missingReport.report.safety_block, true);
  assert.equal(missingReport.report.findings.some((item) => item.reason === "missing_read_only_hint"), true);

  const mixed = {
    ...goodTool,
    annotations: { readOnlyHint: true, destructiveHint: true, idempotentHint: false, openWorldHint: false },
  };
  const mixedReport = await scanCase(mcpHandler({ tools: [mixed], catalogDoc: catalog("0.9"), cardDoc: card() }));
  assert.equal(mixedReport.report.findings.some((item) => item.reason === "contradictory_read_only_and_destructive"), true);
});

test("write verbs and schema composition are safety findings", () => {
  const write = auditTools([{
    tool: {
      name: "delete_item",
      description: "Delete one item",
      inputSchema: { type: "object" },
      annotations: { readOnlyHint: true, destructiveHint: false, idempotentHint: false, openWorldHint: false },
    },
    path: "$.tools[0]",
  }]);
  assert.equal(write.some((item) => item.reason === "write_verb_unannotated"), true);
  const safeWrite = auditTools([{
    tool: {
      name: "delete_item",
      description: "Delete one item",
      inputSchema: { type: "object" },
      annotations: { readOnlyHint: false, destructiveHint: true, idempotentHint: true, openWorldHint: false },
    },
    path: "$.tools[0]",
  }]);
  assert.equal(safeWrite.some((item) => item.reason === "write_verb_unannotated"), false);
  const composed = auditTools([{
    tool: {
      name: "search_docs",
      description: "Search",
      inputSchema: { oneOf: [{ type: "object" }] },
      annotations: goodTool.annotations,
    },
    path: "$.tools[0]",
  }]);
  assert.equal(composed.some((item) => item.reason === "schema_composition"), true);
});

test("redirects, 6to4, and private addresses are blocked before use", async () => {
  const redirected = await scanCase(mcpHandler({ tools: [goodTool], catalogDoc: catalog("0.9"), cardDoc: card(), redirect: true }));
  assert.equal(redirected.report.outcome, "redirect_rejected");
  assert.equal(redirected.report.findings[0].code, "chatgpt_scanner_unreachable");
  assert.equal(redirected.hits.some((hit) => hit.url.startsWith("/secret")), false);

  assert.equal(assessAddress("2002:0808:0808::").reason, "6to4");
  assert.equal(assessAddress("2001:0:4136:e378::").reason, "teredo");
  assert.equal(assessAddress("64:ff9b:1::808:808").reason, "local_nat64");
  assert.equal(assessAddress("10.1.2.3").reason, "rfc1918");
  assert.equal(assessAddress("172.16.0.1").reason, "rfc1918");
  assert.equal(assessAddress("192.168.1.1").reason, "rfc1918");
  assert.equal(assessAddress("100.64.0.1").reason, "cgnat");
  assert.equal(assessAddress("169.254.169.254").reason, "link_local");
  assert.equal(assessAddress("fc00::1").reason, "ula");
  assert.equal(assessAddress("fe80::1").reason, "link_local");
  assert.equal(assessAddress("127.0.0.1").reason, "loopback");
  assert.equal(assessAddress("8.8.8.8").reason, "public");

  const started = Date.now();
  const literal = await scanRemote("https://[2002:0808:0808::1]/mcp", { timeoutMs: 500 });
  assert.equal(literal.outcome, "ssrf_blocked");
  assert.ok(Date.now() - started < 1000);
  const hooked = await scanRemote("https://public.example/mcp", {
    timeoutMs: 500,
    resolve: async () => [{ address: "10.1.2.3", family: 4 }],
  });
  assert.equal(hooked.outcome, "ssrf_blocked");
  const plain = await scanRemote("http://127.0.0.1/mcp", { timeoutMs: 500 });
  assert.equal(plain.outcome, "ssrf_blocked");
});

test("SARIF 2.1.0 lists the Dec 11 rules", () => {
  const report = checkManifest({ author: { display_name: `A${String.fromCodePoint(0x202a)}B` } });
  const sarif = toSarif(report, { artifactUri: "manifest.json" });
  assert.equal(sarif.version, "2.1.0");
  assert.deepEqual(sarif.runs[0].tool.driver.rules.map((rule) => rule.id), SARIF_RULES.map((rule) => rule.id));
  assert.equal(sarif.runs[0].results[0].ruleId, "chatgpt_bidi_or_control_char");
  assert.equal(sarif.runs[0].results[0].message.text.length > 0, true);
  assert.equal(sarif.runs[0].results[0].locations[0].physicalLocation.artifactLocation.uri, "manifest.json");
  assert.equal(sarif.runs[0].tool.driver.name, "chatgpt-plugin-preflight");
});
