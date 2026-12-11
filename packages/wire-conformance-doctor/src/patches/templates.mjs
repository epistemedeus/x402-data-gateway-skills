// SPDX-License-Identifier: MIT
// Canonical patch bodies. Catalog specVersion is 0.9. Server cards omit specVersion.

import { createHash } from "node:crypto";
import { keccak256Hex } from "../keccak256.mjs";

function shaQuoted(text) {
  return `"${createHash("sha256").update(text).digest("hex")}"`;
}

export const SERVER_CARD = {
  $schema: "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
  name: "replace-me",
  version: "1.0.0",
  description: "Streamable HTTP MCP server.",
  remotes: [{ type: "streamable-http", url: "https://example.invalid/mcp" }],
};

export const AI_CATALOG = {
  specVersion: "0.9",
  host: { displayName: "Replace Me" },
  entries: [{
    identifier: "urn:example.invalid:mcp:replace-me",
    type: "application/mcp-server-card+json",
    url: "https://example.invalid/mcp/server-card",
  }],
};

export const PAYMENT = {
  x402Version: 2,
  accepts: [{
    scheme: "exact",
    network: "eip155:8453",
    amount: "1000",
    asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    payTo: "0x1111111111111111111111111111111111111111",
    maxTimeoutSeconds: 60,
  }],
  extensions: {
    bazaar: {
      info: { input: { type: "http", method: "GET" }, output: { type: "json" } },
      schema: { type: "object" },
    },
  },
};

export const AGENT_CARD = {
  name: "replace-me",
  description: "Read-only agent card.",
  url: "https://example.invalid/a2a",
  version: "1.0.0",
  skills: [{ id: "read", name: "Read", description: "Read a public record." }],
};

export const OPENAPI = {
  openapi: "3.1.0",
  info: { title: "Replace Me", version: "1.0.0" },
  paths: {
    "/paid": {
      get: {
        operationId: "readPaid",
        responses: {
          "402": {
            description: "Payment required",
            "x-payment-info": {
              offers: [{
                amount: "1000",
                currency: "USD",
                description: "Read",
                intent: "charge",
                method: "tempo",
              }],
            },
          },
        },
      },
    },
  },
};

export const REGISTRATION = {
  type: "https://eips.ethereum.org/EIPS/eip-8004#registration-v1",
  name: "replace-me",
  description: "ERC-8004 registration document.",
  services: [{ name: "MCP", endpoint: "https://example.invalid/mcp" }],
  registrations: [],
  supportedTrust: [],
};

const CARD_JSON = JSON.stringify(SERVER_CARD);
const CATALOG_JSON = JSON.stringify(AI_CATALOG);
const CARD_ETAG = shaQuoted(CARD_JSON);
const CATALOG_ETAG = shaQuoted(CATALOG_JSON);
const PAYMENT_JSON = JSON.stringify(PAYMENT);
const PAYMENT_B64 = Buffer.from(PAYMENT_JSON, "utf8").toString("base64");
const AGENT_JSON = JSON.stringify(AGENT_CARD);
const OPENAPI_JSON = JSON.stringify(OPENAPI);
const REG_JSON = JSON.stringify(REGISTRATION);
const REG_HASH = keccak256Hex(REG_JSON);
const WWW_AUTH = 'Payment realm="example.invalid", intent="charge", method="tempo", amount="1000", currency="USD"';
const PAYMENT_BODY = JSON.stringify({ error: "payment_required" });

if (Buffer.byteLength(PAYMENT_B64) > 6500) throw new Error("template_budget");

const TOOLS = [{
  name: "read",
  description: "Read a public record.",
  inputSchema: { type: "object", properties: {}, additionalProperties: false },
  annotations: { readOnlyHint: true, destructiveHint: false },
}];

function constBlock(protocols) {
  const set = new Set(protocols);
  const lines = [];
  if (set.has("mcp")) {
    lines.push(`const CARD_JSON = ${JSON.stringify(CARD_JSON)};`);
    lines.push(`const CARD_ETAG = ${JSON.stringify(CARD_ETAG)};`);
    lines.push(`const CATALOG_JSON = ${JSON.stringify(CATALOG_JSON)};`);
    lines.push(`const CATALOG_ETAG = ${JSON.stringify(CATALOG_ETAG)};`);
    lines.push(`const TOOLS = ${JSON.stringify(TOOLS)};`);
    lines.push("export const SERVER_CARD = JSON.parse(CARD_JSON);");
    lines.push("export const AI_CATALOG = JSON.parse(CATALOG_JSON);");
  }
  if (set.has("x402") || set.has("mpp")) {
    lines.push(`const PAYMENT_BODY = ${JSON.stringify(PAYMENT_BODY)};`);
  }
  if (set.has("x402")) {
    lines.push(`const PAYMENT_B64 = ${JSON.stringify(PAYMENT_B64)};`);
    lines.push(`export const PAYMENT = ${JSON.stringify(PAYMENT)};`);
  }
  if (set.has("mpp")) {
    lines.push(`const OPENAPI_JSON = ${JSON.stringify(OPENAPI_JSON)};`);
    lines.push(`const WWW_AUTH = ${JSON.stringify(WWW_AUTH)};`);
  }
  if (set.has("a2a")) lines.push(`const AGENT_JSON = ${JSON.stringify(AGENT_JSON)};`);
  if (set.has("erc8004")) {
    lines.push(`const REG_JSON = ${JSON.stringify(REG_JSON)};`);
    lines.push(`const REG_HASH = ${JSON.stringify(REG_HASH)};`);
  }
  return lines.join("\n");
}

function routeSource(protocols) {
  const set = new Set(protocols);
  const lines = [
    "function route(method, path, headers, rawBody) {",
    '  const normalized = String(path || "/").split("?")[0];',
    '  const bare = normalized.length > 1 && normalized.endsWith("/") ? normalized.slice(0, -1) : (normalized || "/");',
    "  const map = {};",
    "  for (const [key, value] of Object.entries(headers || {})) {",
    '    map[String(key).toLowerCase()] = Array.isArray(value) ? value.join(", ") : String(value);',
    "  }",
    '  const inm = map["if-none-match"] || "";',
    "  function discovery(json, etag, type) {",
    "    const cors = {",
    '      "Access-Control-Allow-Origin": "*",',
    '      "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",',
    '      "Access-Control-Allow-Headers": "Content-Type, Accept, If-None-Match, MCP-Protocol-Version",',
    '      Allow: "GET, HEAD, OPTIONS",',
    "    };",
    '    if (method === "OPTIONS") return { status: 204, headers: cors, body: null };',
    '    if (method !== "GET" && method !== "HEAD") return { status: 405, headers: cors, body: null };',
    "    const matched = inm.split(\",\").some((part) => {",
    "      const token = part.trim();",
    "      return token === \"*\" || token === etag;",
    "    });",
    "    if (matched) return { status: 304, headers: { ...cors, ETag: etag, \"Cache-Control\": \"public, max-age=60\" }, body: null };",
    "    return {",
    "      status: 200,",
    "      headers: { ...cors, \"Content-Type\": type, ETag: etag, \"Cache-Control\": \"public, max-age=60\" },",
    '      body: method === "HEAD" ? null : json,',
    "    };",
    "  }",
  ];
  if (set.has("mcp")) {
    lines.push('  if (bare === "/.well-known/ai-catalog.json") return discovery(CATALOG_JSON, CATALOG_ETAG, "application/ai-catalog+json; charset=utf-8");');
    lines.push('  if (bare === "/.well-known/mcp/server-card.json" || bare.endsWith("/server-card")) return discovery(CARD_JSON, CARD_ETAG, "application/mcp-server-card+json; charset=utf-8");');
    lines.push('  if (method === "POST" && (bare === "/mcp" || bare.endsWith("/mcp"))) {');
    lines.push('    let msg = null;');
    lines.push('    try { msg = JSON.parse(rawBody || ""); } catch { msg = null; }');
    lines.push('    const rpcHeaders = { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8", "MCP-Protocol-Version": "2025-11-25" };');
    lines.push('    if (!msg || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") {');
    lines.push('      return { status: 400, headers: rpcHeaders, body: JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32600, message: "Invalid Request" } }) };');
    lines.push("    }");
    lines.push('    if (msg.method === "notifications/initialized") return { status: 202, headers: rpcHeaders, body: null };');
    lines.push('    if (msg.method === "initialize") {');
    lines.push('      return { status: 200, headers: rpcHeaders, body: JSON.stringify({ jsonrpc: "2.0", id: msg.id, result: { protocolVersion: "2025-11-25", capabilities: { tools: { listChanged: false } }, serverInfo: { name: "replace-me", version: "1.0.0" } } }) };');
    lines.push("    }");
    lines.push('    if (msg.method === "tools/list") {');
    lines.push('      return { status: 200, headers: rpcHeaders, body: JSON.stringify({ jsonrpc: "2.0", id: msg.id, result: { tools: TOOLS } }) };');
    lines.push("    }");
    lines.push('    return { status: 200, headers: rpcHeaders, body: JSON.stringify({ jsonrpc: "2.0", id: msg.id ?? null, error: { code: -32601, message: "Method not found" } }) };');
    lines.push("  }");
  }
  if (set.has("a2a")) {
    lines.push('  if (bare === "/.well-known/agent-card.json" && (method === "GET" || method === "HEAD")) {');
    lines.push('    return { status: 200, headers: { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8" }, body: method === "HEAD" ? null : AGENT_JSON };');
    lines.push("  }");
  }
  if (set.has("erc8004")) {
    lines.push('  if (bare === "/.well-known/agent-registration.json" && (method === "GET" || method === "HEAD")) {');
    lines.push('    return { status: 200, headers: { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8", "X-ERC8004-Response-Hash": REG_HASH }, body: method === "HEAD" ? null : REG_JSON };');
    lines.push("  }");
  }
  if (set.has("mpp")) {
    lines.push('  if (bare === "/openapi.json" && (method === "GET" || method === "HEAD")) {');
    lines.push('    return { status: 200, headers: { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8" }, body: method === "HEAD" ? null : OPENAPI_JSON };');
    lines.push("  }");
  }
  if (set.has("x402") || set.has("mpp")) {
    lines.push("  const pay = {");
    lines.push('    "Access-Control-Allow-Origin": "*",');
    lines.push('    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",');
    lines.push('    "Cache-Control": "no-store",');
    if (set.has("x402")) lines.push('    "Access-Control-Expose-Headers": "PAYMENT-REQUIRED",');
    if (set.has("mpp") && !set.has("x402")) lines.push('    "Access-Control-Expose-Headers": "WWW-Authenticate, Payment-Receipt",');
    if (set.has("mpp") && set.has("x402")) lines.push('    "Access-Control-Expose-Headers": "PAYMENT-REQUIRED, WWW-Authenticate, Payment-Receipt",');
    if (set.has("x402")) lines.push('    "PAYMENT-REQUIRED": PAYMENT_B64,');
    if (set.has("mpp")) lines.push('    "WWW-Authenticate": WWW_AUTH,');
    lines.push("  };");
    lines.push('  if (method === "OPTIONS") return { status: 204, headers: pay, body: null };');
    lines.push('  if (method === "GET" || method === "HEAD") {');
    if (set.has("x402")) {
      lines.push("    if (new TextEncoder().encode(PAYMENT_B64).length > 6500) {");
      lines.push('      return { status: 500, headers: { "Content-Type": "text/plain; charset=utf-8" }, body: "header_budget" };');
      lines.push("    }");
    }
    lines.push('    return { status: 402, headers: { ...pay, "Content-Type": "application/json; charset=utf-8" }, body: method === "HEAD" ? null : PAYMENT_BODY };');
    lines.push("  }");
  }
  lines.push('  return { status: 404, headers: { "Access-Control-Allow-Origin": "*" }, body: null };');
  lines.push("}");
  return lines.join("\n");
}

function expressAdapter() {
  return `
function readRaw(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

export async function handle(req, res) {
  const raw = req.method === "POST" ? await readRaw(req) : "";
  const result = route(req.method || "GET", req.url || "/", req.headers || {}, raw);
  res.writeHead(result.status, result.headers || {});
  if (result.body == null) res.end();
  else res.end(result.body);
}
`.trim();
}

function adapter(framework) {
  if (framework === "express") return expressAdapter();
  if (framework === "vercel") return `${expressAdapter()}\nexport default handle;`;
  if (framework === "cloudflare") {
    return `
export default {
  async fetch(request) {
    const url = new URL(request.url);
    const raw = request.method === "POST" ? await request.text() : "";
    const headers = {};
    request.headers.forEach((value, key) => { headers[key] = value; });
    const result = route(request.method, url.pathname + url.search, headers, raw);
    return new Response(result.body, { status: result.status, headers: result.headers || {} });
  },
};
`.trim();
  }
  if (framework === "nextjs") {
    return `
async function handleWeb(request) {
  const url = new URL(request.url);
  const raw = request.method === "POST" ? await request.text() : "";
  const headers = {};
  request.headers.forEach((value, key) => { headers[key] = value; });
  const result = route(request.method, url.pathname + url.search, headers, raw);
  return new Response(result.body, { status: result.status, headers: result.headers || {} });
}
export function GET(request) { return handleWeb(request); }
export function HEAD(request) { return handleWeb(request); }
export function OPTIONS(request) { return handleWeb(request); }
export function POST(request) { return handleWeb(request); }
`.trim();
  }
  if (framework === "hono") {
    return `
export function apply(app) {
  app.all("*", async (c) => {
    const raw = c.req.method === "POST" ? await c.req.text() : "";
    const headers = {};
    c.req.raw.headers.forEach((value, key) => { headers[key] = value; });
    const url = new URL(c.req.url);
    const result = route(c.req.method, url.pathname + url.search, headers, raw);
    return c.body(result.body, result.status, result.headers || {});
  });
}
`.trim();
  }
  if (framework === "fastify") {
    return `
export async function routes(fastify) {
  fastify.all("/*", async (request, reply) => {
    const raw = typeof request.body === "string" ? request.body : (request.body ? JSON.stringify(request.body) : "");
    const result = route(request.method, request.url || "/", request.headers || {}, raw);
    for (const [key, value] of Object.entries(result.headers || {})) reply.header(key, value);
    reply.code(result.status);
    return result.body ?? "";
  });
}
`.trim();
  }
  throw new Error("unknown_framework");
}

function nginxEscape(json) {
  return json.replaceAll("\\", "\\\\").replaceAll("'", "\\'").replaceAll("$", "\\$");
}

function nginxSource(protocols) {
  const set = new Set(protocols);
  const blocks = ["# wire-conformance-doctor nginx patch"];
  if (set.has("mcp")) {
    blocks.push(`location = /.well-known/ai-catalog.json {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Access-Control-Allow-Methods "GET, HEAD, OPTIONS" always;
  add_header Content-Type "application/ai-catalog+json; charset=utf-8" always;
  add_header ETag '${CATALOG_ETAG}' always;
  default_type application/ai-catalog+json;
  return 200 '${nginxEscape(CATALOG_JSON)}';
}
location = /.well-known/mcp/server-card.json {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Content-Type "application/mcp-server-card+json; charset=utf-8" always;
  add_header ETag '${CARD_ETAG}' always;
  default_type application/mcp-server-card+json;
  return 200 '${nginxEscape(CARD_JSON)}';
}
location = /mcp/server-card {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Content-Type "application/mcp-server-card+json; charset=utf-8" always;
  add_header ETag '${CARD_ETAG}' always;
  default_type application/mcp-server-card+json;
  return 200 '${nginxEscape(CARD_JSON)}';
}`);
  }
  if (set.has("a2a")) {
    blocks.push(`location = /.well-known/agent-card.json {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Content-Type "application/json; charset=utf-8" always;
  default_type application/json;
  return 200 '${nginxEscape(AGENT_JSON)}';
}`);
  }
  if (set.has("erc8004")) {
    blocks.push(`location = /.well-known/agent-registration.json {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Content-Type "application/json; charset=utf-8" always;
  add_header X-ERC8004-Response-Hash "${REG_HASH}" always;
  default_type application/json;
  return 200 '${nginxEscape(REG_JSON)}';
}`);
  }
  if (set.has("mpp")) {
    blocks.push(`location = /openapi.json {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Content-Type "application/json; charset=utf-8" always;
  default_type application/json;
  return 200 '${nginxEscape(OPENAPI_JSON)}';
}
location = /paid {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Access-Control-Expose-Headers "WWW-Authenticate, Payment-Receipt" always;
  add_header WWW-Authenticate '${WWW_AUTH.replaceAll("'", "\\'")}' always;
  default_type application/json;
  return 402 '${nginxEscape(PAYMENT_BODY)}';
}`);
  }
  if (set.has("x402")) {
    blocks.push(`location = /paid {
  add_header Access-Control-Allow-Origin "*" always;
  add_header Access-Control-Expose-Headers "PAYMENT-REQUIRED" always;
  add_header PAYMENT-REQUIRED "${PAYMENT_B64}" always;
  add_header Cache-Control "no-store" always;
  default_type application/json;
  return 402 '${nginxEscape(PAYMENT_BODY)}';
}`);
  }
  return `${blocks.join("\n")}\n`;
}

export function renderPatch({ framework, protocols, codes }) {
  const banner = `wire-conformance-doctor patch ${codes.join(",")} (${framework})`;
  if (framework === "nginx") return `${nginxSource(protocols)}`;
  return `// ${banner}
${constBlock(protocols)}
${routeSource(protocols)}
${adapter(framework)}
`;
}

export const TEMPLATE_FACTS = {
  cardEtag: CARD_ETAG,
  catalogEtag: CATALOG_ETAG,
  paymentB64: PAYMENT_B64,
  registrationHash: REG_HASH,
};
