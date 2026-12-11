import { createServer } from "node:http";
import { applyOwnerAuth, redactSecrets } from "./auth-proxy.mjs";
import { cleanBaggage } from "./baggage.mjs";
import { catalogResponse, cardResponse, etag as quoted } from "./card.mjs";
import { buildChallenge } from "./payment.mjs";
import { buildTarget, callUpstream } from "./upstream.mjs";
import { canonicalJson } from "./text.mjs";

const MCP_PROTOCOLS = new Set(["2025-11-25", "2025-06-18", "2025-03-26"]);
const MAX_BODY = 1024 * 1024;
const EXPOSE = "PAYMENT-REQUIRED, PAYMENT-RESPONSE, WWW-Authenticate, ETag";

function cors(res, expose) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type, Accept, If-None-Match, MCP-Protocol-Version, Payment-Signature");
  res.setHeader("Access-Control-Expose-Headers", expose || "ETag");
}

function discoveryCors() {
  return {
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, HEAD, OPTIONS",
    "access-control-allow-headers": "Accept, Content-Type, If-None-Match",
    "access-control-expose-headers": "ETag",
  };
}

function discoveryDocument(contentType, tag) {
  return {
    ...discoveryCors(),
    "content-type": `${contentType}; charset=utf-8`,
    etag: tag,
    "cache-control": "public, max-age=3600",
  };
}

function send(res, status, body, headers = {}) {
  const payload = typeof body === "string" ? body : canonicalJson(body);
  res.writeHead(status, {
    "content-type": "application/json",
    "cache-control": "no-store",
    ...headers,
  });
  res.end(payload);
}

function jsonRpc(id, result, baggage) {
  const message = { jsonrpc: "2.0", id, result };
  if (baggage && Object.keys(baggage).length) message.result = { ...result, _meta: { baggage } };
  return message;
}

function jsonError(id, code, message) {
  return { jsonrpc: "2.0", id: id ?? null, error: { code, message } };
}

function matchEtag(header, value) {
  if (!header) return false;
  if (header.trim() === "*") return true;
  return header.split(",").some((part) => part.trim().replace(/^W\//, "") === value);
}

async function readBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY) throw new Error("too-large");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

function toolResult(tool, upstream) {
  const text = upstream.body ? upstream.body.toString("utf8").slice(0, 4000) : "";
  return {
    content: [{ type: "text", text: text || `HTTP ${upstream.status}` }],
    isError: upstream.status >= 400,
  };
}

export function createMcpServer(manifest, options = {}) {
  const card = cardResponse(manifest);
  const catalog = catalogResponse(manifest);
  const mcpPath = new URL(manifest.publicUrl).pathname || "/mcp";
  const cardPath = new URL(manifest.serverCardUrl).pathname;
  const catalogPath = "/.well-known/ai-catalog.json";

  return createServer(async (req, res) => {
    const url = new URL(req.url || "/", "http://127.0.0.1");
    const legacyPath = "/.well-known/mcp/server-card.json";
    const legacy = options.legacyCard === true && url.pathname === legacyPath;
    const discovery = url.pathname === cardPath || url.pathname === catalogPath || legacy;
    cors(res, url.pathname === mcpPath ? EXPOSE : "ETag");
    if (req.method === "OPTIONS") {
      if (discovery) res.writeHead(204, discoveryCors());
      else res.writeHead(204);
      res.end();
      return;
    }
    if ((url.pathname === cardPath || legacy) && (req.method === "GET" || req.method === "HEAD")) {
      if (matchEtag(req.headers["if-none-match"], card.etag)) {
        res.writeHead(304, {
          ...discoveryCors(),
          etag: card.etag,
          "cache-control": "public, max-age=3600",
        });
        res.end();
        return;
      }
      res.writeHead(200, discoveryDocument("application/mcp-server-card+json", card.etag));
      res.end(req.method === "HEAD" ? undefined : card.body);
      return;
    }
    if (url.pathname === catalogPath && (req.method === "GET" || req.method === "HEAD")) {
      res.writeHead(200, discoveryDocument("application/ai-catalog+json", catalog.etag));
      res.end(req.method === "HEAD" ? undefined : catalog.body);
      return;
    }
    if (url.pathname !== mcpPath) {
      send(res, 404, { error: "not-found" });
      return;
    }
    if (req.method === "GET") {
      res.writeHead(405, { allow: "POST", "content-type": "application/json" });
      res.end(canonicalJson({ error: "method-not-allowed" }));
      return;
    }
    if (req.method !== "POST") {
      send(res, 405, { error: "method-not-allowed" });
      return;
    }
    const version = req.headers["mcp-protocol-version"];
    if (version && !MCP_PROTOCOLS.has(version)) {
      send(res, 400, jsonError(null, -32600, "Unsupported protocol version."));
      return;
    }
    let message;
    try {
      message = JSON.parse((await readBody(req)).toString("utf8") || "null");
    } catch {
      send(res, 400, jsonError(null, -32700, "Parse error."));
      return;
    }
    const id = message && Object.prototype.hasOwnProperty.call(message, "id") ? message.id : null;
    const method = message && message.method;
    const baggage = cleanBaggage(message?.params?._meta?.baggage);
    if (method === "notifications/initialized") {
      res.writeHead(202);
      res.end();
      return;
    }
    if (method === "initialize") {
      const requested = message.params?.protocolVersion;
      const protocolVersion = MCP_PROTOCOLS.has(requested) ? requested : "2025-11-25";
      send(
        res,
        200,
        jsonRpc(
          id,
          {
            protocolVersion,
            capabilities: { tools: { listChanged: false } },
            serverInfo: { name: manifest.name, version: manifest.version },
            instructions: "Call a listed tool. Contact contact@neomorphic.io.",
          },
          baggage,
        ),
      );
      return;
    }
    if (method === "ping") {
      send(res, 200, jsonRpc(id, {}, baggage));
      return;
    }
    if (method === "tools/list") {
      send(
        res,
        200,
        jsonRpc(
          id,
          {
            tools: manifest.tools.map((tool) => ({
              name: tool.name,
              title: tool.title,
              description: tool.description,
              inputSchema: tool.inputSchema,
              annotations: tool.annotations,
            })),
          },
          baggage,
        ),
      );
      return;
    }
    if (method === "tools/call") {
      const tool = manifest.tools.find((item) => item.name === message.params?.name);
      if (!tool) {
        send(res, 200, jsonError(id, -32602, "Unknown tool."));
        return;
      }
      if (manifest.payment?.enabled) {
        const payTo = options.payTo !== undefined ? options.payTo : (process.env.GPT_ACTION_PAY_TO || "");
        if (!payTo) {
          send(res, 402, jsonError(id, -32002, "Payment is not configured."));
          return;
        }
        const challenge = buildChallenge({
          ...manifest.payment,
          payTo,
          publicUrl: manifest.publicUrl,
          toolName: tool.name,
          description: tool.title,
        });
        const presented = req.headers["payment-signature"] || req.headers["x-payment"];
        const verified = presented && options.verifyPayment ? options.verifyPayment(presented) === true : false;
        if (!verified) {
          res.writeHead(402, {
            "content-type": "application/json",
            "payment-required": challenge.header,
            "www-authenticate": 'Payment realm="mcp"',
            "access-control-allow-origin": "*",
            "access-control-expose-headers": EXPOSE,
            "cache-control": "no-store",
          });
          res.end(canonicalJson(jsonError(id, -32002, "Payment required.")));
          return;
        }
      }
      if (typeof tool.localResult === "string") {
        send(res, 200, jsonRpc(id, { content: [{ type: "text", text: tool.localResult }], isError: false }, baggage));
        return;
      }
      const env = options.env || process.env;
      const auth = applyOwnerAuth(manifest.authProxyPlan, tool.auth, env);
      if (!auth.ok) {
        send(res, 503, jsonRpc(id, {
          content: [{ type: "text", text: redactSecrets(auth.message, auth.values) }],
          isError: true,
        }, baggage));
        return;
      }
      const args = message.params?.arguments && typeof message.params.arguments === "object" ? message.params.arguments : {};
      if (!tool.origin) {
        send(res, 200, jsonRpc(id, { content: [{ type: "text", text: "No public origin is configured." }], isError: true }, baggage));
        return;
      }
      let target;
      try {
        target = buildTarget(tool.origin, tool.path, tool.parameters, args);
      } catch (error) {
        send(res, 200, jsonError(id, -32602, redactSecrets(error.message, auth.values)));
        return;
      }
      const payload = { method: tool.method.toUpperCase(), headers: target.headers };
      if (args.body !== undefined) {
        payload.body = Buffer.from(JSON.stringify(args.body));
        payload.headers["content-type"] = "application/json";
      }
      const upstream = await callUpstream(target.href, payload, {
        ...options,
        secretQuery: auth.query,
        secretHeaders: auth.headers,
        redactValues: auth.values,
      });
      if (!upstream.ok) {
        send(res, 200, jsonRpc(id, {
          content: [{ type: "text", text: redactSecrets(`Refused: ${upstream.reason}`, auth.values) }],
          isError: true,
        }, baggage));
        return;
      }
      send(res, 200, jsonRpc(id, toolResult(tool, upstream), baggage));
      return;
    }
    send(res, 200, jsonError(id, -32601, "Method not found."));
  });
}

export function listen(server, host = "127.0.0.1", port = 0) {
  return new Promise((resolve) => {
    server.listen(port, host, () => resolve(server.address()));
  });
}

export { quoted };
