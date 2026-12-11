// SPDX-License-Identifier: MIT
// MCP server on the official TypeScript SDK transports.

import { randomUUID } from "node:crypto";
import http from "node:http";
import { createInterface } from "node:readline";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { executeTool } from "./bridge.mjs";

export const DEFAULT_PROTOCOL = "2025-06-18";

function publicTool(tool, pay) {
  const readOnly = tool.readOnlyHint != null
    ? tool.readOnlyHint === true
    : tool.transport === "mcp" || tool.transport === "local" || tool.transport === "facade" || !pay;
  return {
    name: tool.name,
    description: tool.description,
    inputSchema: tool.inputSchema || { type: "object", properties: {} },
    annotations: {
      readOnlyHint: tool.name === "call_endpoint" ? !pay : readOnly,
      destructiveHint: false,
    },
  };
}

function toolResult(result) {
  return {
    content: [{ type: "text", text: result.text }],
    isError: result.isError === true,
  };
}

export function createBridgeServer({ tools, ctx, version = "0.2.0", name = "x402-mcp-bridge", instructions }) {
  const byName = new Map(tools.map((tool) => [tool.name, tool]));
  const server = new Server(
    { name, version },
    {
      capabilities: { tools: { listChanged: false } },
      instructions: instructions || (ctx.pay
        ? "Spend caps are checked before a payment header is attached. Identical cached results are not bought twice."
        : "Dry-run is on. Tool calls return the live price quote and do not pay. Set X402_SIGNER_FILE and start with --pay to settle."),
    },
  );
  server.setRequestHandler(ListToolsRequestSchema, async () => ({
    tools: tools.map((tool) => publicTool(tool, ctx.pay)),
  }));
  server.setRequestHandler(CallToolRequestSchema, async (request) => {
    const params = request.params || {};
    const tool = byName.get(params.name);
    if (!tool) {
      return toolResult({ isError: true, text: JSON.stringify({ error: "unknown_tool" }) });
    }
    try {
      if (typeof tool.invoke === "function") {
        return toolResult(await tool.invoke(params.arguments || {}, ctx));
      }
      return toolResult(await executeTool(tool, params.arguments || {}, ctx));
    } catch (error) {
      return toolResult({
        isError: true,
        text: JSON.stringify({ error: error.message || "tool_error" }),
      });
    }
  });
  return server;
}

export function createMcpHandler(options) {
  const server = createBridgeServer(options);
  const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
  const pending = new Map();
  clientTransport.onmessage = (message) => {
    if (!message || message.id == null) return;
    const waiter = pending.get(message.id);
    if (!waiter) return;
    pending.delete(message.id);
    waiter(message);
  };
  const ready = (async () => {
    await server.connect(serverTransport);
    await clientTransport.start();
  })();
  return async function handleMcpMessage(message) {
    await ready;
    if (!message || message.jsonrpc !== "2.0" || typeof message.method !== "string") {
      return { jsonrpc: "2.0", id: message && message.id != null ? message.id : null, error: { code: -32600, message: "Invalid Request" } };
    }
    if (!Object.prototype.hasOwnProperty.call(message, "id")) {
      await clientTransport.send(message);
      return null;
    }
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        pending.delete(message.id);
        reject(new Error("mcp_timeout"));
      }, 30000);
      pending.set(message.id, (value) => {
        clearTimeout(timer);
        resolve(value);
      });
      clientTransport.send(message).catch((error) => {
        clearTimeout(timer);
        pending.delete(message.id);
        reject(error);
      });
    });
  };
}

async function legacyServeStdio(handle, input, output) {
  const lines = createInterface({ input, crlfDelay: Infinity });
  for await (const line of lines) {
    const text = line.trim();
    if (!text) continue;
    let message;
    try {
      message = JSON.parse(text);
    } catch {
      output.write(`${JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } })}\n`);
      continue;
    }
    const response = await handle(message);
    if (response) output.write(`${JSON.stringify(response)}\n`);
  }
}

export async function serveStdio(serverOrHandle, input = process.stdin, output = process.stdout) {
  if (typeof serverOrHandle === "function") return legacyServeStdio(serverOrHandle, input, output);
  const transport = new StdioServerTransport(input, output);
  await new Promise((resolve, reject) => {
    transport.onclose = () => resolve();
    serverOrHandle.connect(transport).catch(reject);
  });
}

function eventStreamResponse(res) {
  const originalWriteHead = res.writeHead.bind(res);
  const originalEnd = res.end.bind(res);
  const chunks = [];
  let statusCode = 200;
  let headerObj = {};
  res.writeHead = (status, reason, headers) => {
    statusCode = status;
    if (reason && typeof reason === "object") headerObj = { ...reason };
    else headerObj = { ...(headers || {}) };
    return res;
  };
  res.write = (chunk, encoding, callback) => {
    if (chunk) chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
    if (typeof encoding === "function") encoding();
    else if (typeof callback === "function") callback();
    return true;
  };
  res.end = (chunk, encoding, callback) => {
    if (chunk) chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
    const raw = Buffer.concat(chunks).toString("utf8");
    const body = `event: message\ndata: ${raw}\n\n`;
    const headers = {};
    for (const [key, value] of Object.entries(headerObj)) {
      const lower = key.toLowerCase();
      if (lower === "content-type" || lower === "content-length" || lower === "transfer-encoding") continue;
      headers[key] = value;
    }
    headers["Content-Type"] = "text/event-stream";
    headers["Cache-Control"] = "no-cache";
    headers["Content-Length"] = Buffer.byteLength(body);
    originalWriteHead(statusCode, headers);
    return originalEnd(body, encoding, callback);
  };
  return res;
}

export function startHttpServer({ server, port = 0, host = "127.0.0.1" }) {
  const transport = new StreamableHTTPServerTransport({
    sessionIdGenerator: () => randomUUID(),
    enableJsonResponse: true,
  });
  const connected = server.connect(transport);
  const httpServer = http.createServer(async (req, res) => {
    const requestUrl = new URL(req.url || "/", "http://127.0.0.1");
    const bare = requestUrl.pathname.length > 1 && requestUrl.pathname.endsWith("/")
      ? requestUrl.pathname.slice(0, -1)
      : requestUrl.pathname;
    if (bare !== "/mcp" && bare !== "/") {
      res.writeHead(404, { "content-type": "application/json; charset=utf-8" });
      res.end(JSON.stringify({ error: "not_found" }));
      return;
    }
    if (req.method === "OPTIONS") {
      res.writeHead(204, {
        "access-control-allow-origin": "http://127.0.0.1",
        "access-control-allow-methods": "POST, GET, DELETE, OPTIONS",
        "access-control-allow-headers": "Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version",
      });
      res.end();
      return;
    }
    if (req.method !== "POST" && req.method !== "GET" && req.method !== "DELETE") {
      res.writeHead(405, { "content-type": "application/json; charset=utf-8", allow: "GET, POST, DELETE, OPTIONS" });
      res.end(JSON.stringify({ error: "method_not_allowed" }));
      return;
    }
    await connected;
    const accept = String(req.headers.accept || "");
    const sseOnly = accept.includes("text/event-stream") && !accept.includes("application/json");
    if (req.method === "POST" && (!accept.includes("application/json") || !accept.includes("text/event-stream"))) {
      req.headers.accept = "application/json, text/event-stream";
    }
    const response = sseOnly ? eventStreamResponse(res) : res;
    try {
      await transport.handleRequest(req, response);
    } catch {
      if (!res.headersSent) {
        res.writeHead(500, { "content-type": "application/json; charset=utf-8" });
        res.end(JSON.stringify({ error: "transport_failed" }));
      }
    }
  });
  return new Promise((resolve, reject) => {
    httpServer.once("error", reject);
    httpServer.listen(port, host, () => {
      const address = httpServer.address();
      const bound = typeof address === "object" && address ? address.port : port;
      resolve({
        port: bound,
        url: `http://${host}:${bound}/mcp`,
        close: () => new Promise((done) => {
          transport.close().catch(() => {});
          server.close().catch(() => {});
          httpServer.closeAllConnections?.();
          httpServer.close(() => done());
        }),
      });
    });
  });
}
