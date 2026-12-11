// SPDX-License-Identifier: MIT
// Load x402 catalogs, OpenAPI 3.1 documents, MPP OpenAPI files, MCP tool lists, and fix bundles.

import { schemaDigestOf } from "./contract-cache.mjs";

import { createRequire } from "node:module";

const pkg = createRequire(import.meta.url)("../package.json");
export const USER_AGENT = `x402-mcp-bridge/${pkg.version}`;

export const PRESETS = {
  samedaydesk: [
    "https://agents.samedaydesk.com/.well-known/x402",
    "https://agents.samedaydesk.com/openapi.json",
  ],
  neomorphic: [
    "https://api.neomorphic.io/commons/mcp",
    "https://neomorphic.io/api/lab/v1/fix-bundles",
  ],
};

const METHODS = ["get", "post", "put", "patch", "delete", "head"];

export function toolName(raw, fallback = "tool") {
  const cleaned = String(raw || fallback)
    .replace(/[^A-Za-z0-9_.-]+/g, "_")
    .replace(/^_+/, "")
    .slice(0, 64);
  return cleaned || "tool";
}

function objectSchema(properties, required = [], additionalProperties = false) {
  return {
    type: "object",
    properties: properties || {},
    required: Array.isArray(required) ? required : [],
    additionalProperties,
  };
}

function inputFromRequest(request) {
  const schema = request && request.schema;
  const props = schema && schema.properties ? schema.properties : {};
  if (props.queryParams && props.queryParams.type === "object") {
    return {
      schema: objectSchema(props.queryParams.properties, props.queryParams.required, false),
      location: "query",
    };
  }
  if (props.body && (props.body.properties || props.body.type === "object" || props.body.type === "array")) {
    return {
      schema: objectSchema(
        props.body.properties,
        props.body.required,
        props.body.additionalProperties === true,
      ),
      location: "body",
    };
  }
  return { schema: objectSchema({}, [], false), location: "query" };
}

function inputFromOperation(operation) {
  const properties = {};
  const required = [];
  let hasPath = false;
  for (const param of operation.parameters || []) {
    if (!param || typeof param.name !== "string") continue;
    if (param.in !== "query" && param.in !== "path") continue;
    const schema = param.schema && typeof param.schema === "object" ? { ...param.schema } : { type: "string" };
    if (param.description && !schema.description) schema.description = param.description;
    properties[param.name] = schema;
    if (param.required) required.push(param.name);
    if (param.in === "path") hasPath = true;
  }
  const body = operation.requestBody
    && operation.requestBody.content
    && operation.requestBody.content["application/json"]
    && operation.requestBody.content["application/json"].schema;
  if (body && typeof body === "object" && (body.properties || body.type === "object")) {
    return {
      schema: objectSchema(body.properties, body.required, body.additionalProperties === true),
      location: "body",
    };
  }
  return {
    schema: objectSchema(properties, required, false),
    location: hasPath ? "path" : "query",
  };
}

function outputSchema(operation) {
  const response = operation && operation.responses && operation.responses["200"];
  const content = response && response.content && response.content["application/json"];
  return content && content.schema ? content.schema : null;
}

function priceUsdFromPayment(info) {
  const price = info && info.price;
  if (!price || typeof price !== "object") return null;
  if (price.currency !== "USD" || typeof price.amount !== "string") return null;
  return /^\d+(\.\d{1,6})?$/.test(price.amount) ? price.amount : null;
}

function operationIsPaid(operation) {
  if (!operation || typeof operation !== "object") return false;
  if (operation["x-payment-info"]) return true;
  return Boolean(operation.responses && operation.responses["402"]);
}

export function toolFromX402Item(item, origin) {
  if (!item || typeof item !== "object") return null;
  const request = item.request || {};
  const resource = item.resource || {};
  let route = typeof resource.routeTemplate === "string" ? resource.routeTemplate : "";
  let absolute = typeof request.url === "string" ? request.url : (typeof resource.url === "string" ? resource.url : "");
  if (!absolute && route) absolute = new URL(route, origin).toString();
  if (!absolute) return null;
  let parsed;
  try {
    parsed = new URL(absolute);
  } catch {
    return null;
  }
  if (!route) route = parsed.pathname;
  const method = String(request.method || "GET").toUpperCase();
  const id = item.identity && item.identity.id
    ? item.identity.id
    : route.replace(/^\//, "").replaceAll("/", "_");
  const input = inputFromRequest(request);
  const accept = Array.isArray(item.accepts) ? item.accepts[0] : null;
  const mediaType = resource.mimeType || "application/json";
  const tool = {
    name: toolName(id, route),
    description: typeof resource.description === "string" && resource.description.trim()
      ? resource.description.trim()
      : `Call ${method} ${route}`,
    inputSchema: input.schema,
    transport: "http",
    method,
    url: `${parsed.origin}${route}`,
    route,
    location: input.location,
    mediaType,
    declared: accept ? {
      network: accept.network || null,
      asset: accept.asset || null,
      amount: accept.amount != null ? String(accept.amount) : null,
      payTo: accept.payTo || null,
    } : null,
    priceUsd: null,
    schemaDigestSource: { kind: "x402", route, method, mediaType },
  };
  tool.schemaDigest = schemaDigestOf(tool.schemaDigestSource);
  return tool;
}

function toolFromOperation(route, method, operation, origin, servers) {
  const input = inputFromOperation(operation);
  const pay = operation["x-payment-info"];
  const mediaType = "application/json";
  let url;
  try {
    const server = Array.isArray(servers) && servers[0] && typeof servers[0].url === "string"
      ? servers[0].url
      : origin;
    url = new URL(route, server.endsWith("/") ? server : `${server}/`).toString();
  } catch {
    return null;
  }
  const parsed = new URL(url);
  const id = operation.operationId || pay && pay.operation && pay.operation.id || `${method}_${route}`;
  const description = operation.description || operation.summary || `Call ${method.toUpperCase()} ${route}`;
  const responseSchema = outputSchema(operation);
  const tool = {
    name: toolName(id, route),
    description: String(description).trim(),
    inputSchema: input.schema,
    transport: "http",
    method: method.toUpperCase(),
    url: `${parsed.origin}${parsed.pathname}`,
    route: parsed.pathname,
    location: input.location,
    mediaType,
    declared: null,
    priceUsd: priceUsdFromPayment(pay),
    schemaDigestSource: {
      kind: "openapi",
      route: parsed.pathname,
      method: method.toUpperCase(),
      mediaType,
      responseSchema,
    },
  };
  tool.schemaDigest = schemaDigestOf(tool.schemaDigestSource);
  return tool;
}

export function toolsFromOpenApi(doc, origin) {
  const paths = doc && doc.paths;
  if (!paths || typeof paths !== "object") return [];
  const found = [];
  let paidMarkers = 0;
  for (const [route, pathItem] of Object.entries(paths)) {
    if (!pathItem || typeof pathItem !== "object") continue;
    for (const method of METHODS) {
      const operation = pathItem[method];
      if (!operation || typeof operation !== "object") continue;
      if (operationIsPaid(operation)) paidMarkers += 1;
      const tool = toolFromOperation(route, method, operation, origin, doc.servers);
      if (tool) {
        tool.paidMarker = operationIsPaid(operation);
        found.push(tool);
      }
    }
  }
  const selected = paidMarkers > 0 ? found.filter((tool) => tool.paidMarker) : found;
  for (const tool of selected) delete tool.paidMarker;
  return selected;
}

function toolsFromBundles(doc) {
  const list = Array.isArray(doc)
    ? doc
    : doc.bundles || doc.fixes || doc["fix-bundles"] || null;
  if (!Array.isArray(list)) return [];
  const tools = [];
  for (const item of list) {
    if (!item || typeof item !== "object") continue;
    if (item.resource || item.accepts || item.openapi) continue;
    const id = item.id || item.slug || item.name;
    if (!id) continue;
    const endpoint = item.endpoint || item.url;
    const description = item.description || item.summary || item.title || String(id);
    if (typeof endpoint === "string" && /^https?:\/\//.test(endpoint)) {
      let parsed;
      try {
        parsed = new URL(endpoint);
      } catch {
        continue;
      }
      const tool = {
        name: toolName(id),
        description: String(description),
        inputSchema: objectSchema(
          item.inputSchema && item.inputSchema.properties,
          item.inputSchema && item.inputSchema.required,
          false,
        ),
        transport: "http",
        method: String(item.method || "GET").toUpperCase(),
        url: parsed.toString(),
        route: parsed.pathname,
        location: item.method && String(item.method).toUpperCase() !== "GET" ? "body" : "query",
        mediaType: item.mediaType || "application/json",
        declared: null,
        priceUsd: null,
        schemaDigestSource: { kind: "bundle", id: String(id), endpoint },
      };
      tool.schemaDigest = schemaDigestOf(tool.schemaDigestSource);
      tools.push(tool);
      continue;
    }
    const record = {
      id: String(id),
      title: item.title || String(id),
      description: String(description),
    };
    const tool = {
      name: toolName(id),
      description: String(description),
      inputSchema: objectSchema({}, [], false),
      transport: "local",
      mediaType: "application/json",
      record,
      schemaDigestSource: { kind: "bundle-local", id: String(id) },
    };
    tool.schemaDigest = schemaDigestOf(tool.schemaDigestSource);
    tools.push(tool);
  }
  return tools;
}

function toolsFromMcpSnapshot(doc) {
  const list = Array.isArray(doc.tools)
    ? doc.tools
    : doc.result && Array.isArray(doc.result.tools)
      ? doc.result.tools
      : null;
  if (!list) return [];
  return list.map((tool) => {
    const name = toolName(tool.name || "tool");
    const built = {
      name,
      description: tool.description || name,
      inputSchema: tool.inputSchema || objectSchema({}, [], false),
      transport: "mcp",
      remoteName: tool.name || name,
      mediaType: "application/json",
      schemaDigestSource: { kind: "mcp-snapshot", name: tool.name || name },
    };
    built.schemaDigest = schemaDigestOf(built.schemaDigestSource);
    return built;
  });
}

export function toolsFromDocument(doc, sourceUrl) {
  if (!doc || typeof doc !== "object") return [];
  const origin = (() => {
    try {
      return new URL(sourceUrl).origin;
    } catch {
      return "https://example.invalid";
    }
  })();
  if (typeof doc.openapi === "string" || typeof doc.swagger === "string") return toolsFromOpenApi(doc, origin);
  if (doc.x402Version != null && Array.isArray(doc.items)) {
    return doc.items.map((item) => toolFromX402Item(item, origin)).filter(Boolean);
  }
  if (Array.isArray(doc.resources)) {
    return doc.resources.map((item) => toolFromX402Item(item, origin)).filter(Boolean);
  }
  const mcp = toolsFromMcpSnapshot(doc);
  if (mcp.length) return mcp;
  return toolsFromBundles(doc);
}

function propertyCount(tool) {
  const props = tool.inputSchema && tool.inputSchema.properties;
  return props ? Object.keys(props).length : 0;
}

function mergeHttp(left, right) {
  const primary = propertyCount(right) > propertyCount(left) ? right : left;
  const secondary = primary === left ? right : left;
  const description = (left.description || "").length >= (right.description || "").length
    ? left.description
    : right.description;
  const declared = left.declared && left.declared.payTo ? left.declared : (right.declared || left.declared);
  return {
    ...primary,
    description,
    declared,
    priceUsd: left.priceUsd || right.priceUsd || null,
    schemaDigest: primary.schemaDigest || secondary.schemaDigest,
    schemaDigestSource: primary.schemaDigestSource || secondary.schemaDigestSource,
  };
}

export function mergeTools(groups) {
  const map = new Map();
  for (const tool of groups.flat()) {
    if (!tool) continue;
    if (tool.transport !== "http") {
      map.set(`${tool.transport}:${tool.name}`, tool);
      continue;
    }
    let pathname = tool.route;
    try {
      pathname = new URL(tool.url).pathname;
    } catch {
      // Keep the route recorded on the tool.
    }
    const key = `${tool.method} ${pathname}`;
    const prev = map.get(key);
    map.set(key, prev ? mergeHttp(prev, tool) : tool);
  }
  const seen = new Map();
  for (const tool of map.values()) {
    const count = seen.get(tool.name) || 0;
    seen.set(tool.name, count + 1);
    if (count > 0) tool.name = toolName(`${tool.name}_${count + 1}`);
  }
  return [...map.values()];
}

async function readJson(response) {
  const text = await response.text();
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export async function loadMcpTools(url, fetchImpl = globalThis.fetch) {
  const headers = {
    accept: "application/json, text/event-stream",
    "content-type": "application/json",
    "user-agent": USER_AGENT,
  };
  const initRes = await fetchImpl(url, {
    method: "POST",
    headers,
    redirect: "manual",
    signal: AbortSignal.timeout(20000),
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 1,
      method: "initialize",
      params: {
        protocolVersion: "2025-06-18",
        capabilities: {},
        clientInfo: { name: "x402-mcp-bridge", version: "0.1.0" },
      },
    }),
  });
  if (initRes.status < 200 || initRes.status >= 300) return [];
  const session = initRes.headers.get("mcp-session-id");
  if (session) headers["mcp-session-id"] = session;
  const initBody = await readJson(initRes);
  if (!initBody || !initBody.result || !initBody.result.protocolVersion) return [];
  await fetchImpl(url, {
    method: "POST",
    headers,
    redirect: "manual",
    signal: AbortSignal.timeout(20000),
    body: JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }),
  }).catch(() => null);
  const listRes = await fetchImpl(url, {
    method: "POST",
    headers,
    redirect: "manual",
    signal: AbortSignal.timeout(20000),
    body: JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} }),
  });
  const listBody = await readJson(listRes);
  const tools = listBody && listBody.result && Array.isArray(listBody.result.tools) ? listBody.result.tools : [];
  return tools.map((tool) => {
    const name = toolName(tool.name || "tool");
    const built = {
      name,
      description: tool.description || name,
      inputSchema: tool.inputSchema || objectSchema({}, [], false),
      transport: "mcp",
      mcpUrl: url,
      remoteName: tool.name || name,
      session: session || null,
      mediaType: "application/json",
      schemaDigestSource: { kind: "mcp", url, name: tool.name || name },
    };
    built.schemaDigest = schemaDigestOf(built.schemaDigestSource);
    return built;
  });
}

export async function loadCatalogSource(url, fetchImpl = globalThis.fetch) {
  const parsed = new URL(url);
  if (parsed.pathname.endsWith("/mcp")) {
    const tools = await loadMcpTools(url, fetchImpl);
    if (tools.length) return { tools, warning: null };
  }
  const response = await fetchImpl(url, {
    method: "GET",
    redirect: "follow",
    signal: AbortSignal.timeout(20000),
    headers: { accept: "application/json", "user-agent": USER_AGENT },
  });
  if (!response.ok) {
    return { tools: [], warning: `${url} returned HTTP ${response.status}` };
  }
  const doc = await readJson(response);
  if (!doc) return { tools: [], warning: `${url} was not JSON` };
  const tools = toolsFromDocument(doc, response.url || url);
  if (!tools.length) return { tools: [], warning: `${url} listed no tools` };
  return { tools, warning: null };
}

export async function loadCatalog(urls, fetchImpl = globalThis.fetch) {
  const groups = [];
  const warnings = [];
  for (const url of urls) {
    try {
      const loaded = await loadCatalogSource(url, fetchImpl);
      groups.push(loaded.tools);
      if (loaded.warning) warnings.push(loaded.warning);
    } catch (error) {
      warnings.push(`${url} failed: ${error.message || "load_failed"}`);
      groups.push([]);
    }
  }
  return { tools: mergeTools(groups), warnings };
}

export function catalogHosts(tools) {
  const hosts = new Set();
  for (const tool of tools) {
    const raw = tool.url || tool.mcpUrl;
    if (!raw) continue;
    try {
      hosts.add(new URL(raw).hostname.toLowerCase());
    } catch {
      // Skip a tool whose URL is not absolute.
    }
  }
  return [...hosts];
}
