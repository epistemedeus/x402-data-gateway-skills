// SPDX-License-Identifier: MIT
// MCP stdio server and optional local Streamable HTTP server.

import { randomUUID } from "node:crypto";
import http from "node:http";
import { createInterface } from "node:readline";
import { executeTool } from "./bridge.mjs";

export const DEFAULT_PROTOCOL = "2025-06-18";
const SUPPORTED = new Set(["2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"]);

function errorResult(id, code, message) {
  return { jsonrpc: "2.0", id: id ?? null, error: { code, message } };
}

function publicTool(tool, pay) {
  return {
    name: tool.name,
    description: tool.description,
    inputSchema: tool.inputSchema || { type: "object", properties: {} },
    annotations: {
      readOnlyHint: tool.transport === "mcp" || tool.transport === "local" || !pay,
      destructiveHint: false,
    },
  };
}

export function createMcpHandler({ tools, ctx, version = "0.1.0" }) {
  const byName = new Map(tools.map((tool) => [tool.name, tool]));

  return async function handleMcpMessage(message) {
    if (!message || message.jsonrpc !== "2.0" || typeof message.method !== "string") {
      return errorResult(message && message.id, -32600, "Invalid Request");
    }
    const notification = !Object.prototype.hasOwnProperty.call(message, "id");
    if (message.method === "notifications/initialized" || message.method === "notifications/cancelled") return null;
    if (message.method === "ping") {
      return notification ? null : { jsonrpc: "2.0", id: message.id, result: {} };
    }
    if (message.method === "initialize") {
      if (notification) return null;
      const requested = message.params && message.params.protocolVersion;
      const protocolVersion = SUPPORTED.has(requested) ? requested : DEFAULT_PROTOCOL;
      return {
        jsonrpc: "2.0",
        id: message.id,
        result: {
          protocolVersion,
          capabilities: { tools: { listChanged: false } },
          serverInfo: { name: "x402-mcp-bridge", version },
          instructions: ctx.pay
            ? "Spend caps are checked before a payment header is attached. Identical cached results are not bought twice."
            : "Dry-run is on. Tool calls return the live price quote and do not pay. Set X402_SIGNER_FILE and start with --pay to settle.",
        },
      };
    }
    if (message.method === "tools/list") {
      if (notification) return null;
      return {
        jsonrpc: "2.0",
        id: message.id,
        result: { tools: tools.map((tool) => publicTool(tool, ctx.pay)) },
      };
    }
    if (message.method === "tools/call") {
      if (notification) return null;
      const params = message.params || {};
      const tool = byName.get(params.name);
      if (!tool) return errorResult(message.id, -32602, "Unknown tool");
      try {
        const result = await executeTool(tool, params.arguments || {}, ctx);
        return {
          jsonrpc: "2.0",
          id: message.id,
          result: {
            content: [{ type: "text", text: result.text }],
            isError: result.isError === true,
          },
        };
      } catch (error) {
        return {
          jsonrpc: "2.0",
          id: message.id,
          result: {
            content: [{ type: "text", text: JSON.stringify({ error: error.message || "tool_error" }) }],
            isError: true,
          },
        };
      }
    }
    if (notification) return null;
    return errorResult(message.id, -32601, "Method not found");
  };
}

export async function serveStdio(handle, input = process.stdin, output = process.stdout) {
  const lines = createInterface({ input, crlfDelay: Infinity });
  for await (const line of lines) {
    const text = line.trim();
    if (!text) continue;
    let message;
    try {
      message = JSON.parse(text);
    } catch {
      output.write(`${JSON.stringify(errorResult(null, -32700, "Parse error"))}\n`);
      continue;
    }
    const response = await handle(message);
    if (response) output.write(`${JSON.stringify(response)}\n`);
  }
}

function readRaw(req, limit = 1_000_000) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on("data", (chunk) => {
      total += chunk.length;
      if (total > limit) {
        reject(new Error("body_too_large"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

export function startHttpServer({ handle, port = 0, host = "127.0.0.1" }) {
  const sessions = new Map();
  const server = http.createServer(async (req, res) => {
    const requestUrl = new URL(req.url || "/", "http://127.0.0.1");
    const bare = requestUrl.pathname.length > 1 && requestUrl.pathname.endsWith("/")
      ? requestUrl.pathname.slice(0, -1)
      : requestUrl.pathname;
    const cors = {
      "Access-Control-Allow-Origin": "http://127.0.0.1",
      "Access-Control-Allow-Methods": "POST, GET, DELETE, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version",
      "Access-Control-Expose-Headers": "Mcp-Session-Id, MCP-Protocol-Version",
    };
    if (req.method === "OPTIONS" && (bare === "/mcp" || bare === "/")) {
      res.writeHead(204, cors);
      res.end();
      return;
    }
    if ((bare === "/mcp" || bare === "/") && req.method === "GET") {
      const session = req.headers["mcp-session-id"];
      if (!session || !sessions.has(session)) {
        res.writeHead(400, { ...cors, "Content-Type": "application/json; charset=utf-8" });
        res.end(JSON.stringify({ error: "session_required" }));
        return;
      }
      res.writeHead(200, {
        ...cors,
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "Mcp-Session-Id": session,
        "MCP-Protocol-Version": sessions.get(session),
      });
      res.write(": stream open\n\n");
      return;
    }
    if ((bare === "/mcp" || bare === "/") && req.method === "DELETE") {
      const session = req.headers["mcp-session-id"];
      if (session) sessions.delete(session);
      res.writeHead(204, cors);
      res.end();
      return;
    }
    if ((bare === "/mcp" || bare === "/") && req.method === "POST") {
      let raw = "";
      try {
        raw = await readRaw(req);
      } catch {
        res.writeHead(413, { ...cors, "Content-Type": "application/json; charset=utf-8" });
        res.end(JSON.stringify({ error: "body_too_large" }));
        return;
      }
      let message = null;
      try {
        message = JSON.parse(raw || "");
      } catch {
        message = null;
      }
      const sessionHeader = req.headers["mcp-session-id"];
      const initializing = message && message.method === "initialize";
      if (!initializing && (!sessionHeader || !sessions.has(sessionHeader))) {
        res.writeHead(400, { ...cors, "Content-Type": "application/json; charset=utf-8" });
        res.end(JSON.stringify({ error: "session_required" }));
        return;
      }
      const response = await handle(message);
      const session = initializing ? randomUUID() : sessionHeader;
      if (initializing && response && response.result) {
        sessions.set(session, response.result.protocolVersion || DEFAULT_PROTOCOL);
      }
      const headers = {
        ...cors,
        "MCP-Protocol-Version": (response && response.result && response.result.protocolVersion) || sessions.get(session) || DEFAULT_PROTOCOL,
        "Mcp-Session-Id": session,
      };
      if (!response) {
        res.writeHead(202, headers);
        res.end();
        return;
      }
      const body = JSON.stringify(response);
      const accept = String(req.headers.accept || "");
      const jsonOk = accept.includes("application/json") || !accept.includes("text/event-stream");
      if (!jsonOk) {
        res.writeHead(200, { ...headers, "Content-Type": "text/event-stream", "Cache-Control": "no-cache" });
        res.end(`event: message\ndata: ${body}\n\n`);
        return;
      }
      res.writeHead(200, { ...headers, "Content-Type": "application/json; charset=utf-8" });
      res.end(body);
      return;
    }
    res.writeHead(404, { ...cors, "Content-Type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ error: "not_found" }));
  });

  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(port, host, () => {
      const address = server.address();
      const bound = typeof address === "object" && address ? address.port : port;
      resolve({
        port: bound,
        url: `http://${host}:${bound}/mcp`,
        close: () => new Promise((done) => {
          server.closeAllConnections?.();
          server.close(() => done());
        }),
      });
    });
  });
}
