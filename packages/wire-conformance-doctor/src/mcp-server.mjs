// SPDX-License-Identifier: MIT
// Read-only MCP server over stdio and Streamable HTTP.
// Discovery documents pass this package's own SEP-2127 checks.

import { createHash } from "node:crypto";
import http from "node:http";
import { createInterface } from "node:readline";
import { diagnose, verifyReceiptHash } from "./diagnose.mjs";
import { generatePatch } from "./patches/index.mjs";

const PROTOCOL = "2025-11-25";

export const MCP_TOOLS = [
  {
    name: "check_agent_wire",
    description: "Read-only wire diagnosis for one URL. Sends no payment and no tool call to the target.",
    inputSchema: {
      type: "object",
      properties: {
        url: { type: "string" },
        protocols: { type: "string" },
        allowLoopback: { type: "boolean" },
      },
      required: ["url"],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false },
  },
  {
    name: "generate_wire_patch",
    description: "Return a drop-in patch for one framework and a comma-separated failure code list.",
    inputSchema: {
      type: "object",
      properties: {
        framework: { type: "string" },
        codes: { type: "string" },
      },
      required: ["framework", "codes"],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false },
  },
  {
    name: "verify_receipt_hash",
    description: "Check an out-of-body Keccak-256 hash of a seller-pull receipt.",
    inputSchema: {
      type: "object",
      properties: {
        receipt: { type: "object" },
        receiptBytes: { type: "string" },
        responseHash: { type: "string" },
      },
      required: ["responseHash"],
      additionalProperties: false,
    },
    annotations: { readOnlyHint: true, destructiveHint: false },
  },
];

function shaQuoted(text) {
  return `"${createHash("sha256").update(text).digest("hex")}"`;
}

function documents(origin) {
  const card = {
    $schema: "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
    name: "wire-conformance-doctor",
    version: "1.0.0",
    description: "Streamable HTTP MCP server.",
    remotes: [{ type: "streamable-http", url: `${origin}/mcp` }],
  };
  const catalog = {
    specVersion: "0.9",
    host: { displayName: "Wire Conformance Doctor" },
    entries: [{
      identifier: "urn:wire-conformance-doctor:mcp",
      type: "application/mcp-server-card+json",
      url: `${origin}/mcp/server-card`,
    }],
  };
  const cardJson = JSON.stringify(card);
  const catalogJson = JSON.stringify(catalog);
  return {
    cardJson,
    catalogJson,
    cardEtag: shaQuoted(cardJson),
    catalogEtag: shaQuoted(catalogJson),
  };
}

function discoveryResult(method, headers, json, etag, type) {
  const cors = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept, If-None-Match, MCP-Protocol-Version",
    Allow: "GET, HEAD, OPTIONS",
  };
  if (method === "OPTIONS") return { status: 204, headers: cors, body: null };
  if (method !== "GET" && method !== "HEAD") return { status: 405, headers: cors, body: null };
  const inm = headers["if-none-match"] || "";
  const matched = String(inm).split(",").some((part) => {
    const token = part.trim();
    return token === "*" || token === etag;
  });
  if (matched) {
    return { status: 304, headers: { ...cors, ETag: etag, "Cache-Control": "public, max-age=60" }, body: null };
  }
  return {
    status: 200,
    headers: {
      ...cors,
      "Content-Type": type,
      ETag: etag,
      "Cache-Control": "public, max-age=60",
    },
    body: method === "HEAD" ? null : json,
  };
}

function writeResult(res, result) {
  res.writeHead(result.status, result.headers || {});
  if (result.body == null) res.end();
  else res.end(result.body);
}

async function readRaw(req) {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  return Buffer.concat(chunks).toString("utf8");
}

function toolResult(id, payload, isError = false) {
  return {
    jsonrpc: "2.0",
    id,
    result: {
      content: [{ type: "text", text: JSON.stringify(payload) }],
      isError,
    },
  };
}

function errorResult(id, code, message) {
  return { jsonrpc: "2.0", id: id ?? null, error: { code, message } };
}

async function callTool(name, args) {
  const input = args && typeof args === "object" ? args : {};
  if (name === "check_agent_wire") {
    if (typeof input.url !== "string" || input.url.length === 0) throw new Error("url_required");
    return diagnose(input.url, {
      protocols: input.protocols,
      allowLoopback: input.allowLoopback === true,
    });
  }
  if (name === "generate_wire_patch") {
    return generatePatch({ framework: input.framework, codes: input.codes });
  }
  if (name === "verify_receipt_hash") return verifyReceiptHash(input);
  throw new Error("unknown_tool");
}

export async function handleMcpMessage(message) {
  if (!message || message.jsonrpc !== "2.0" || typeof message.method !== "string") {
    return errorResult(message && message.id, -32600, "Invalid Request");
  }
  const notification = !Object.prototype.hasOwnProperty.call(message, "id");
  if (message.method === "notifications/initialized") return null;
  if (message.method === "ping") {
    return notification ? null : { jsonrpc: "2.0", id: message.id, result: {} };
  }
  if (message.method === "initialize") {
    if (notification) return null;
    return {
      jsonrpc: "2.0",
      id: message.id,
      result: {
        protocolVersion: PROTOCOL,
        capabilities: { tools: { listChanged: false } },
        serverInfo: { name: "wire-conformance-doctor", version: "1.0.0" },
      },
    };
  }
  if (message.method === "tools/list") {
    if (notification) return null;
    return { jsonrpc: "2.0", id: message.id, result: { tools: MCP_TOOLS } };
  }
  if (message.method === "tools/call") {
    if (notification) return null;
    const params = message.params || {};
    try {
      const payload = await callTool(params.name, params.arguments);
      return toolResult(message.id, payload, false);
    } catch (error) {
      return toolResult(message.id, { error: error.message || "tool_error" }, true);
    }
  }
  if (notification) return null;
  return errorResult(message.id, -32601, "Method not found");
}

async function handleHttp(req, res) {
  const host = req.headers.host || "127.0.0.1";
  const origin = `http://${host}`;
  const docs = documents(origin);
  const path = String(req.url || "/").split("?")[0];
  const bare = path.length > 1 && path.endsWith("/") ? path.slice(0, -1) : path;
  const method = req.method || "GET";
  if (bare === "/.well-known/ai-catalog.json") {
    writeResult(res, discoveryResult(method, req.headers, docs.catalogJson, docs.catalogEtag, "application/ai-catalog+json; charset=utf-8"));
    return;
  }
  if (bare === "/.well-known/mcp/server-card.json" || bare === "/mcp/server-card") {
    writeResult(res, discoveryResult(method, req.headers, docs.cardJson, docs.cardEtag, "application/mcp-server-card+json; charset=utf-8"));
    return;
  }
  if (bare === "/mcp" && method === "POST") {
    const raw = await readRaw(req);
    let message = null;
    try {
      message = JSON.parse(raw || "");
    } catch {
      message = null;
    }
    const response = await handleMcpMessage(message);
    const headers = {
      "Access-Control-Allow-Origin": "*",
      "Content-Type": "application/json; charset=utf-8",
      "MCP-Protocol-Version": PROTOCOL,
    };
    if (!response) {
      res.writeHead(202, headers);
      res.end();
      return;
    }
    res.writeHead(200, headers);
    res.end(JSON.stringify(response));
    return;
  }
  if (bare === "/mcp" && method === "OPTIONS") {
    writeResult(res, discoveryResult("OPTIONS", req.headers, "", '"none"', "application/json; charset=utf-8"));
    return;
  }
  res.writeHead(404, { "Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8" });
  res.end(JSON.stringify({ error: "not_found" }));
}

export function startMcpHttpServer(options = {}) {
  const host = options.host || "127.0.0.1";
  const port = Number.isInteger(options.port) ? options.port : 0;
  const server = http.createServer((req, res) => {
    handleHttp(req, res).catch(() => {
      if (!res.headersSent) res.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("doctor_error");
    });
  });
  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(port, host, () => {
      const addr = server.address();
      const bound = typeof addr === "object" && addr ? addr.port : port;
      const origin = `http://${host}:${bound}`;
      resolve({
        origin,
        url: `${origin}/mcp`,
        port: bound,
        close: () => new Promise((done) => {
          server.closeAllConnections?.();
          server.close(() => done());
        }),
      });
    });
  });
}

export async function serveStdio(input = process.stdin, output = process.stdout) {
  const rl = createInterface({ input, crlfDelay: Infinity });
  for await (const line of rl) {
    const text = line.trim();
    if (!text) continue;
    let message;
    try {
      message = JSON.parse(text);
    } catch {
      output.write(`${JSON.stringify(errorResult(null, -32700, "Parse error"))}\n`);
      continue;
    }
    const response = await handleMcpMessage(message);
    if (response) output.write(`${JSON.stringify(response)}\n`);
  }
}
