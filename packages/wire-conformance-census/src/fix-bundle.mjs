// SPDX-License-Identifier: MIT
// Deterministic seller-pull patches for the eight measured failure classes.

export const FAILURE_CODES = [
  "x402_header_overflow_8192",
  "x402_header_over_6500",
  "cors_missing_payment_required",
  "x402_missing_bazaar_extension",
  "sep2127_missing_canonical_server_card",
  "sep2127_missing_ai_catalog",
  "mcp_missing_readonly_hint",
  "a2a_invalid_or_missing_card",
];

const PROTOCOL = {
  x402_header_overflow_8192: "x402",
  x402_header_over_6500: "x402",
  cors_missing_payment_required: "x402",
  x402_missing_bazaar_extension: "x402",
  sep2127_missing_canonical_server_card: "mcp",
  sep2127_missing_ai_catalog: "mcp",
  mcp_missing_readonly_hint: "mcp",
  a2a_invalid_or_missing_card: "a2a",
};

const ROOT = {
  x402_header_overflow_8192: "The PAYMENT-REQUIRED field value is larger than 8192 bytes, or the response header block is larger than 8192 bytes. Send one compact base64 JSON object instead of a duplicated or padded challenge.",
  x402_header_over_6500: "The PAYMENT-REQUIRED field value is between 6501 and 8192 bytes. Trim optional discovery fields so the base64 value is at or under 6500 bytes.",
  cors_missing_payment_required: "The 402 response omits Access-Control-Allow-Origin or does not list PAYMENT-REQUIRED in Access-Control-Expose-Headers, so a browser page cannot read the challenge.",
  x402_missing_bazaar_extension: "The decoded payment challenge has no extensions.bazaar object, so discovery clients skip the resource.",
  sep2127_missing_canonical_server_card: "GET of the MCP URL plus /server-card did not return 200 with media type application/mcp-server-card+json, a JSON object containing $schema, name, and remotes, an ETag, and Access-Control-Allow-Origin *.",
  sep2127_missing_ai_catalog: "GET /.well-known/ai-catalog.json did not return 200 with media type application/ai-catalog+json and a JSON object that has specVersion plus an entries array.",
  mcp_missing_readonly_hint: "One or more tools omit a boolean annotations.readOnlyHint. Clients that follow the December 2026 custom MCP rule treat a missing hint as a write action.",
  a2a_invalid_or_missing_card: "GET /.well-known/agent-card.json did not return 200 JSON with name, a url or supportedInterfaces field, and a skills array.",
};

const PAYMENT = {
  x402Version: 2,
  accepts: [{ scheme: "exact", network: "eip155:8453" }],
  extensions: { bazaar: { discoverable: true } },
};

const CARD = {
  $schema: "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
  name: "replace-me",
  version: "1.0.0",
  description: "Streamable HTTP MCP server.",
  remotes: [{ type: "streamable-http", url: "https://example.invalid/mcp" }],
};

const CATALOG = {
  specVersion: "0.9",
  host: { displayName: "Replace Me" },
  entries: [{
    identifier: "urn:air:example.invalid:mcp:replace-me",
    type: "application/mcp-server-card+json",
    url: "https://example.invalid/mcp/server-card",
  }],
};

const ETAG = {
  catalog: JSON.stringify('"catalog-v1"'),
  card: JSON.stringify('"card-v1"'),
  legacy: JSON.stringify('"legacy-v1"'),
};

const AGENT = {
  name: "replace-me",
  url: "https://example.invalid/a2a",
  skills: [{ id: "read", name: "Read" }],
};

const PAYMENT_B64 = Buffer.from(JSON.stringify(PAYMENT), "utf8").toString("base64");

function literal(value) {
  return JSON.stringify(value);
}

function x402Express(code) {
  return `// ${code}
const payload = ${literal(PAYMENT)};
const encoded = btoa(JSON.stringify(payload));
if (new TextEncoder().encode(encoded).length > 6500) throw new Error("header_budget");

export async function handle(req, res) {
  const headers = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Expose-Headers": "PAYMENT-REQUIRED",
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept",
    "Cache-Control": "no-store",
  };
  if (req.method === "OPTIONS" || req.method === "HEAD") {
    res.writeHead(204, headers);
    res.end();
    return;
  }
  if (req.method !== "GET") {
    res.writeHead(405, headers);
    res.end();
    return;
  }
  res.writeHead(402, {
    ...headers,
    "Content-Type": "application/json",
    "PAYMENT-REQUIRED": encoded,
  });
  res.end(JSON.stringify({ error: "payment_required" }));
}
`;
}

function x402Worker(code) {
  return `// ${code}
const payload = ${literal(PAYMENT)};
const encoded = btoa(JSON.stringify(payload));

export default {
  async fetch(request) {
    if (new TextEncoder().encode(encoded).length > 6500) {
      return new Response("header_budget", { status: 500 });
    }
    const headers = new Headers({
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Expose-Headers": "PAYMENT-REQUIRED",
      "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type, Accept",
      "Cache-Control": "no-store",
    });
    if (request.method === "OPTIONS" || request.method === "HEAD") {
      return new Response(null, { status: 204, headers });
    }
    if (request.method !== "GET") return new Response(null, { status: 405, headers });
    headers.set("Content-Type", "application/json");
    headers.set("PAYMENT-REQUIRED", encoded);
    return new Response(JSON.stringify({ error: "payment_required" }), { status: 402, headers });
  },
};
`;
}

function x402Nginx(code) {
  return `# ${code}
location = /paid {
  default_type application/json;
  add_header Access-Control-Allow-Origin "*" always;
  add_header Access-Control-Expose-Headers "PAYMENT-REQUIRED" always;
  add_header Cache-Control "no-store" always;
  add_header PAYMENT-REQUIRED "${PAYMENT_B64}" always;
  return 402 '{"error":"payment_required"}';
}
`;
}

function mcpExpress(code) {
  return `// ${code}
const card = ${literal(CARD)};
const catalog = ${literal(CATALOG)};
const tools = [{
  name: "read",
  description: "Read a public record",
  inputSchema: { type: "object", properties: {} },
  annotations: { readOnlyHint: true },
}];

async function readJson(req) {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const raw = Buffer.concat(chunks).toString("utf8");
  if (!raw) return null;
  return JSON.parse(raw);
}

export async function handle(req, res) {
  const path = req.url.split("?")[0];
  const cors = { "Access-Control-Allow-Origin": "*" };
  if (req.method === "GET" && path === "/.well-known/ai-catalog.json") {
    res.writeHead(200, { ...cors, "Content-Type": "application/ai-catalog+json", ETag: ${ETAG.catalog} });
    res.end(JSON.stringify(catalog));
    return;
  }
  if (req.method === "GET" && path === "/.well-known/mcp/server-card.json") {
    res.writeHead(200, { ...cors, "Content-Type": "application/mcp-server-card+json", ETag: ${ETAG.legacy} });
    res.end(JSON.stringify(card));
    return;
  }
  if (req.method === "GET" && path.endsWith("/server-card")) {
    res.writeHead(200, { ...cors, "Content-Type": "application/mcp-server-card+json", ETag: ${ETAG.card} });
    res.end(JSON.stringify(card));
    return;
  }
  if (req.method === "POST") {
    const msg = await readJson(req);
    if (msg && msg.method === "initialize") {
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
    if (msg && msg.method === "tools/list") {
      res.writeHead(200, { ...cors, "Content-Type": "application/json" });
      res.end(JSON.stringify({ jsonrpc: "2.0", id: msg.id, result: { tools } }));
      return;
    }
  }
  res.writeHead(404, cors);
  res.end();
}
`;
}

function mcpWorker(code) {
  return `// ${code}
const card = ${literal(CARD)};
const catalog = ${literal(CATALOG)};
const tools = [{
  name: "read",
  description: "Read a public record",
  inputSchema: { type: "object", properties: {} },
  annotations: { readOnlyHint: true },
}];

function jsonResponse(body, status, headers) {
  return new Response(JSON.stringify(body), { status, headers });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const cors = { "Access-Control-Allow-Origin": "*" };
    if (request.method === "GET" && url.pathname === "/.well-known/ai-catalog.json") {
      return jsonResponse(catalog, 200, { ...cors, "Content-Type": "application/ai-catalog+json", ETag: ${ETAG.catalog} });
    }
    if (request.method === "GET" && url.pathname === "/.well-known/mcp/server-card.json") {
      return jsonResponse(card, 200, { ...cors, "Content-Type": "application/mcp-server-card+json", ETag: ${ETAG.legacy} });
    }
    if (request.method === "GET" && url.pathname.endsWith("/server-card")) {
      return jsonResponse(card, 200, { ...cors, "Content-Type": "application/mcp-server-card+json", ETag: ${ETAG.card} });
    }
    if (request.method === "POST") {
      const msg = await request.json();
      if (msg.method === "initialize") {
        return jsonResponse({
          jsonrpc: "2.0",
          id: msg.id,
          result: {
            protocolVersion: "2025-11-25",
            capabilities: { tools: {} },
            serverInfo: { name: "replace-me", version: "1.0.0" },
          },
        }, 200, { ...cors, "Content-Type": "application/json" });
      }
      if (msg.method === "tools/list") {
        return jsonResponse({ jsonrpc: "2.0", id: msg.id, result: { tools } }, 200, { ...cors, "Content-Type": "application/json" });
      }
    }
    return new Response(null, { status: 404, headers: cors });
  },
};
`;
}

function nginxJson(value) {
  return JSON.stringify(value).replaceAll("$", "\\\\u0024").replaceAll("'", "");
}

function mcpNginx(code) {
  const card = nginxJson(CARD);
  const catalog = nginxJson(CATALOG);
  return `# ${code}
location = /.well-known/ai-catalog.json {
  default_type application/ai-catalog+json;
  add_header Access-Control-Allow-Origin "*" always;
  add_header ETag '"catalog-v1"' always;
  return 200 '${catalog}';
}
location = /.well-known/mcp/server-card.json {
  default_type application/mcp-server-card+json;
  add_header Access-Control-Allow-Origin "*" always;
  add_header ETag '"legacy-v1"' always;
  return 200 '${card}';
}
location = /mcp/server-card {
  default_type application/mcp-server-card+json;
  add_header Access-Control-Allow-Origin "*" always;
  add_header ETag '"card-v1"' always;
  return 200 '${card}';
}
`;
}

function a2aExpress(code) {
  return `// ${code}
const card = ${literal(AGENT)};
export async function handle(req, res) {
  const path = req.url.split("?")[0];
  if (req.method === "GET" && path === "/.well-known/agent-card.json") {
    res.writeHead(200, { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" });
    res.end(JSON.stringify(card));
    return;
  }
  res.writeHead(404);
  res.end();
}
`;
}

function a2aWorker(code) {
  return `// ${code}
const card = ${literal(AGENT)};
export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/.well-known/agent-card.json") {
      return Response.json(card, { headers: { "Access-Control-Allow-Origin": "*" } });
    }
    return new Response(null, { status: 404 });
  },
};
`;
}

function a2aNginx(code) {
  return `# ${code}
location = /.well-known/agent-card.json {
  default_type application/json;
  add_header Access-Control-Allow-Origin "*" always;
  return 200 '${JSON.stringify(AGENT)}';
}
`;
}

export function expressSource(code) {
  if (!FAILURE_CODES.includes(code)) throw new Error("unknown_failure");
  if (PROTOCOL[code] === "x402") return x402Express(code);
  if (PROTOCOL[code] === "a2a") return a2aExpress(code);
  return mcpExpress(code);
}

export function workerSource(code) {
  if (PROTOCOL[code] === "x402") return x402Worker(code);
  if (PROTOCOL[code] === "a2a") return a2aWorker(code);
  return mcpWorker(code);
}

export function nginxSource(code) {
  if (PROTOCOL[code] === "x402") return x402Nginx(code);
  if (PROTOCOL[code] === "a2a") return a2aNginx(code);
  return mcpNginx(code);
}

function verifyCommand(code) {
  if (PROTOCOL[code] === "x402") {
    return 'curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 "$TARGET"';
  }
  if (code === "sep2127_missing_ai_catalog") {
    return 'curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 -H "Accept: application/ai-catalog+json, application/json" "$ORIGIN/.well-known/ai-catalog.json"';
  }
  if (code === "a2a_invalid_or_missing_card") {
    return 'curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 -H "Accept: application/json" "$ORIGIN/.well-known/agent-card.json"';
  }
  if (code === "mcp_missing_readonly_hint") {
    return 'curl -sS -D - --http1.1 --max-redirs 0 --max-time 6 -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" -H "MCP-Protocol-Version: 2025-11-25" --data "{\\"jsonrpc\\":\\"2.0\\",\\"id\\":2,\\"method\\":\\"tools/list\\",\\"params\\":{}}" "$MCP_URL"';
  }
  return 'curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 -H "Accept: application/mcp-server-card+json, application/json" "$MCP_URL/server-card"';
}

function receipt(code, observed) {
  return {
    schema: "neomorphic.lab.conformance-receipt.v1",
    sellerPull: true,
    nonzero: false,
    settlementBacked: false,
    failure_code: code,
    protocol: PROTOCOL[code],
    observed,
    checks: {
      header_value_max_bytes: 6500,
      header_block_max_bytes: 8192,
    },
  };
}

export function buildFixBundles(observed = {}) {
  return {
    schema: "neomorphic.wire.fix-bundles.v1",
    bundles: FAILURE_CODES.map((code) => ({
      failure_code: code,
      observed: observed[code] || 0,
      root_cause: ROOT[code],
      patches: {
        express: expressSource(code),
        cloudflare_worker: workerSource(code),
        nginx: nginxSource(code),
      },
      verify_command: verifyCommand(code),
      receipt_template: receipt(code, observed[code] || 0),
    })),
  };
}
