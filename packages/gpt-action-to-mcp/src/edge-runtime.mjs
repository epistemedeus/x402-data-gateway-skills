import { applyOwnerAuth, mergeOwnerHeaders, redactSecrets } from "./auth-proxy.mjs";
import { cleanBaggage } from "./baggage.mjs";
import { buildEdgeChallenge } from "./challenge-pure.mjs";
import { classifyUrl } from "./ssrf.mjs";

const MCP_PROTOCOLS = new Set(["2025-11-25", "2025-06-18", "2025-03-26"]);
const EXPOSE = "PAYMENT-REQUIRED, PAYMENT-RESPONSE, WWW-Authenticate, ETag";
const MAX_BODY = 1024 * 1024;

function corsHeaders(path, mcpPath) {
  return {
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, POST, HEAD, OPTIONS",
    "access-control-allow-headers": "Content-Type, Accept, If-None-Match, MCP-Protocol-Version, Payment-Signature",
    "access-control-expose-headers": path === mcpPath ? EXPOSE : "ETag",
  };
}

function withCors(headers, path, mcpPath) {
  return { ...corsHeaders(path, mcpPath), ...headers };
}

function textResponse(status, body, headers) {
  return new Response(body, { status, headers });
}

function jsonResponse(status, value, headers) {
  return textResponse(status, JSON.stringify(value), {
    "content-type": "application/json",
    "cache-control": "no-store",
    ...headers,
  });
}

function matchEtag(header, value) {
  if (!header) return false;
  if (header.trim() === "*") return true;
  return header.split(",").some((part) => part.trim().replace(/^W\//, "") === value);
}

function forwardedPath(value) {
  if (!value) return "";
  try {
    const path = value.startsWith("http") ? new URL(value).pathname : value.split("?")[0];
    if (typeof path !== "string" || !path.startsWith("/") || path.startsWith("//")) return "";
    return path;
  } catch {
    return "";
  }
}

function routePath(request) {
  const url = new URL(request.url);
  let path = url.pathname;
  if (path === "/api/mcp") {
    const forwarded = forwardedPath(request.headers.get("x-forwarded-uri") || request.headers.get("x-original-url") || "");
    path = forwarded || "/mcp";
  } else if (path.startsWith("/api/mcp/")) {
    const rest = path.slice("/api/mcp".length);
    if (rest.startsWith("/.well-known/") || rest.startsWith("/mcp")) path = rest;
    else path = rest || "/mcp";
  }
  return path;
}

function discoveryPaths(manifest) {
  const mcpPath = new URL(manifest.publicUrl).pathname || "/mcp";
  const cardPath = new URL(manifest.serverCardUrl).pathname;
  return {
    mcpPath,
    cardPath,
    catalogPath: "/.well-known/ai-catalog.json",
    legacyPath: "/.well-known/mcp/server-card.json",
  };
}

function discoveryCors() {
  return {
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, HEAD, OPTIONS",
    "access-control-allow-headers": "Accept, Content-Type, If-None-Match",
    "access-control-expose-headers": "ETag",
  };
}

function discoveryDocument(contentType, etag) {
  return {
    ...discoveryCors(),
    "content-type": `${contentType}; charset=utf-8`,
    etag,
    "cache-control": "public, max-age=3600",
  };
}

function jsonRpc(id, result, baggage) {
  const message = { jsonrpc: "2.0", id, result };
  if (baggage && Object.keys(baggage).length) message.result = { ...result, _meta: { baggage } };
  return message;
}

function jsonError(id, code, message) {
  return { jsonrpc: "2.0", id: id ?? null, error: { code, message } };
}

async function readJson(request) {
  const length = Number(request.headers.get("content-length") || "0");
  if (Number.isFinite(length) && length > MAX_BODY) throw new Error("too-large");
  const text = await request.text();
  if (text.length > MAX_BODY) throw new Error("too-large");
  return JSON.parse(text || "null");
}

function publicTool(tool) {
  return {
    name: tool.name,
    title: tool.title,
    description: tool.description,
    inputSchema: tool.inputSchema,
    annotations: tool.annotations,
  };
}

async function callEdge(target, method, headers, body, secretQuery, env) {
  const kind = classifyUrl(target, { allowHttp: env && env.allowHttp === true });
  if (kind.blocked || kind.allowCall !== true) return { ok: false, reason: kind.reason || "blocked" };
  const url = new URL(target);
  for (const item of secretQuery || []) {
    if (!item || typeof item.name !== "string") continue;
    url.searchParams.append(item.name, String(item.value ?? ""));
  }
  const transport = env && typeof env.fetch === "function" ? env.fetch.bind(env) : globalThis.fetch;
  let response;
  try {
    response = await transport(url.toString(), {
      method,
      headers,
      body: body === undefined ? undefined : body,
      redirect: "manual",
    });
  } catch {
    return { ok: false, reason: "upstream-error" };
  }
  if (response.status >= 300 && response.status < 400) return { ok: false, reason: "redirect" };
  const bytes = new Uint8Array(await response.arrayBuffer());
  const slice = bytes.subarray(0, 4000);
  return { ok: true, status: response.status, text: new TextDecoder().decode(slice) };
}

function buildTarget(origin, path, parameters, args) {
  const url = new URL(origin);
  const rendered = path.replace(/\{([^}]+)\}/g, (_match, name) => {
    const param = parameters.find((item) => item.in === "path" && item.name === name);
    const value = args[param ? param.arg : name];
    if (value === undefined || value === null) throw new Error(`Missing path value ${name}`);
    return encodeURIComponent(String(value));
  });
  const extra = rendered.startsWith("/") ? rendered : `/${rendered}`;
  url.pathname = `${url.pathname.replace(/\/$/, "")}${extra}`;
  url.search = "";
  url.hash = "";
  const headers = {};
  for (const param of parameters || []) {
    const value = args[param.arg];
    if (value === undefined) continue;
    if (param.in === "query") url.searchParams.append(param.name, String(value));
    if (param.in === "header") {
      const text = String(value);
      if (/[\r\n\u0000]/.test(text) || text.length > 4000) throw new Error("Invalid header value");
      headers[param.name] = text;
    }
  }
  return { href: url.toString(), headers };
}

export async function handleRequest(request, env, manifest, assets) {
  const source = env || {};
  const paths = discoveryPaths(manifest);
  const method = request.method || "GET";
  const path = routePath(request);
  const discovery = path === paths.cardPath || path === paths.catalogPath || path === paths.legacyPath;
  if (method === "OPTIONS") {
    const headers = discovery ? discoveryCors() : corsHeaders(path, paths.mcpPath);
    return new Response(null, { status: 204, headers });
  }
  if ((path === paths.cardPath || path === paths.legacyPath) && (method === "GET" || method === "HEAD")) {
    const inm = request.headers.get("if-none-match");
    if (matchEtag(inm, assets.cardEtag)) {
      return new Response(null, {
        status: 304,
        headers: {
          ...discoveryCors(),
          etag: assets.cardEtag,
          "cache-control": "public, max-age=3600",
        },
      });
    }
    return textResponse(200, method === "HEAD" ? null : assets.cardBody, discoveryDocument("application/mcp-server-card+json", assets.cardEtag));
  }
  if (path === paths.catalogPath && (method === "GET" || method === "HEAD")) {
    return textResponse(200, method === "HEAD" ? null : assets.catalogBody, discoveryDocument("application/ai-catalog+json", assets.catalogEtag));
  }
  if (path !== paths.mcpPath) {
    return jsonResponse(404, { error: "not-found" }, withCors({}, path, paths.mcpPath));
  }
  if (method === "GET" || method === "HEAD") {
    return jsonResponse(405, { error: "method-not-allowed" }, withCors({
      allow: "POST",
      "content-type": "application/json",
    }, path, paths.mcpPath));
  }
  if (method !== "POST") {
    return jsonResponse(405, { error: "method-not-allowed" }, withCors({}, path, paths.mcpPath));
  }
  const version = request.headers.get("mcp-protocol-version");
  if (version && !MCP_PROTOCOLS.has(version)) {
    return jsonResponse(400, jsonError(null, -32600, "Unsupported protocol version."), withCors({}, path, paths.mcpPath));
  }
  let message;
  try {
    message = await readJson(request);
  } catch {
    return jsonResponse(400, jsonError(null, -32700, "Parse error."), withCors({}, path, paths.mcpPath));
  }
  const id = message && Object.prototype.hasOwnProperty.call(message, "id") ? message.id : null;
  const rpc = message && message.method;
  const baggage = cleanBaggage(message?.params?._meta?.baggage);
  const cors = withCors({}, path, paths.mcpPath);
  if (rpc === "notifications/initialized") return new Response(null, { status: 202, headers: cors });
  if (rpc === "initialize") {
    const requested = message.params?.protocolVersion;
    const protocolVersion = MCP_PROTOCOLS.has(requested) ? requested : "2025-11-25";
    return jsonResponse(200, jsonRpc(id, {
      protocolVersion,
      capabilities: { tools: { listChanged: false } },
      serverInfo: { name: manifest.name, version: manifest.version },
      instructions: "Call a listed tool. Contact contact@neomorphic.io.",
    }, baggage), cors);
  }
  if (rpc === "ping") return jsonResponse(200, jsonRpc(id, {}, baggage), cors);
  if (rpc === "tools/list") {
    return jsonResponse(200, jsonRpc(id, { tools: (manifest.tools || []).map(publicTool) }, baggage), cors);
  }
  if (rpc === "tools/call") {
    const tool = (manifest.tools || []).find((item) => item.name === message.params?.name);
    if (!tool) return jsonResponse(200, jsonError(id, -32602, "Unknown tool."), cors);
    if (manifest.payment?.enabled) {
      const payTo = source.GPT_ACTION_PAY_TO || "";
      if (!payTo) return jsonResponse(402, jsonError(id, -32002, "Payment is not configured."), cors);
      let challenge;
      try {
        challenge = buildEdgeChallenge({
          amount: manifest.payment.amount,
          network: manifest.payment.network,
          asset: manifest.payment.asset,
          payTo,
          mpp: manifest.payment.mpp === true,
          mppNetwork: manifest.payment.mppNetwork,
          publicUrl: manifest.publicUrl,
          toolName: tool.name,
          description: tool.title,
          serviceName: manifest.payment.serviceName,
          tags: manifest.payment.tags,
        });
      } catch {
        return jsonResponse(402, jsonError(id, -32002, "Payment is not configured."), cors);
      }
      const presented = request.headers.get("payment-signature") || request.headers.get("x-payment");
      const verified = presented && typeof source.verifyPayment === "function" ? source.verifyPayment(presented) === true : false;
      if (!verified) {
        return jsonResponse(402, jsonError(id, -32002, "Payment required."), {
          ...cors,
          "payment-required": challenge.header,
          "www-authenticate": 'Payment realm="mcp"',
          "access-control-expose-headers": EXPOSE,
          "cache-control": "no-store",
        });
      }
    }
    if (typeof tool.localResult === "string") {
      return jsonResponse(200, jsonRpc(id, {
        content: [{ type: "text", text: tool.localResult }],
        isError: false,
      }, baggage), cors);
    }
    const auth = applyOwnerAuth(manifest.authProxyPlan, tool.auth, source);
    if (!auth.ok) {
      return jsonResponse(503, jsonRpc(id, {
        content: [{ type: "text", text: redactSecrets(auth.message, auth.values) }],
        isError: true,
      }, baggage), cors);
    }
    if (!tool.origin) {
      return jsonResponse(200, jsonRpc(id, {
        content: [{ type: "text", text: "No public origin is configured." }],
        isError: true,
      }, baggage), cors);
    }
    const args = message.params?.arguments && typeof message.params.arguments === "object" ? message.params.arguments : {};
    let target;
    try {
      target = buildTarget(tool.origin, tool.path, tool.parameters || [], args);
    } catch (error) {
      const text = redactSecrets(error instanceof Error ? error.message : "Invalid arguments.", auth.values);
      return jsonResponse(200, jsonError(id, -32602, text), cors);
    }
    const headers = mergeOwnerHeaders({ accept: "application/json", ...target.headers }, auth.headers);
    let body;
    if (args.body !== undefined) {
      body = JSON.stringify(args.body);
      headers["content-type"] = "application/json";
    }
    const upstream = await callEdge(target.href, tool.method.toUpperCase(), headers, body, auth.query, source);
    if (!upstream.ok) {
      return jsonResponse(200, jsonRpc(id, {
        content: [{ type: "text", text: redactSecrets(`Refused: ${upstream.reason}`, auth.values) }],
        isError: true,
      }, baggage), cors);
    }
    const text = redactSecrets(upstream.text || `HTTP ${upstream.status}`, auth.values);
    return jsonResponse(200, jsonRpc(id, {
      content: [{ type: "text", text: text || `HTTP ${upstream.status}` }],
      isError: upstream.status >= 400,
    }, baggage), cors);
  }
  return jsonResponse(200, jsonError(id, -32601, "Method not found."), cors);
}
