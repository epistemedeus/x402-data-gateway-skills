// SPDX-License-Identifier: MIT
// Three MCP tools over one OpenAPI 3.x document. Calls stay on the spec server.

import { readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { USER_AGENT } from "./catalog.mjs";
import { createGuardedPaymentHeaders, inspectPaymentChallenge } from "./payment-adapters.mjs";
import { appendReceipt } from "./quote-parser.mjs";

export const DEFAULT_OPENAPI_URL = "https://agents.samedaydesk.com/openapi.json";

const METHODS = ["get", "post", "put", "patch", "delete", "head"];
const BLOCKED_REQUEST_HEADERS = new Set([
  "host",
  "forwarded",
  "x-forwarded-host",
  "x-forwarded-for",
  "x-forwarded-proto",
  "x-forwarded-port",
  "x-real-ip",
  "via",
  "connection",
  "keep-alive",
  "transfer-encoding",
  "content-length",
  "upgrade",
  "proxy-authorization",
  "proxy-connection",
  "te",
  "trailer",
]);
const ALLOWED_REQUEST_HEADERS = new Set([
  "accept",
  "authorization",
  "content-type",
  "x-api-key",
  "x-credits-token",
]);
const SAFE_RESPONSE_HEADERS = new Set([
  "content-type",
  "cache-control",
  "x-request-id",
]);

const SEARCH_SCHEMA = {
  type: "object",
  properties: {
    query: { type: "string", description: "Words matched against the operation id, path, summary, and tags." },
    method: { type: "string", description: "HTTP method filter, such as GET." },
    tag: { type: "string", description: "OpenAPI tag filter." },
    limit: { type: "integer", description: "Maximum rows. Default 20, cap 50." },
  },
  additionalProperties: false,
};

const DESCRIBE_SCHEMA = {
  type: "object",
  properties: {
    operationId: { type: "string" },
    method: { type: "string" },
    path: { type: "string" },
  },
  additionalProperties: false,
};

const CALL_SCHEMA = {
  type: "object",
  properties: {
    operationId: { type: "string" },
    method: { type: "string" },
    path: { type: "string" },
    query: { type: "object", description: "Query parameters and path parameters declared by the operation." },
    body: { description: "JSON request body when the operation declares one." },
    headers: { type: "object", description: "Optional accept, authorization, x-api-key, or X-Credits-Token headers." },
    dryRun: { type: "boolean", description: "When true, a 402 quote is returned and nothing is signed." },
  },
  additionalProperties: false,
};

function bundledPath() {
  return new URL("./fixtures/openapi-fallback.json", import.meta.url);
}

export function readBundledOpenApi() {
  return JSON.parse(readFileSync(bundledPath(), "utf8"));
}

function parseOpenApi(text) {
  const doc = JSON.parse(text);
  if (!doc || typeof doc !== "object" || typeof doc.openapi !== "string" || !doc.openapi.startsWith("3.")) {
    throw new Error("openapi_3_required");
  }
  return doc;
}

async function fetchOpenApi(url, fetchImpl) {
  const response = await fetchImpl(url, {
    method: "GET",
    redirect: "manual",
    signal: AbortSignal.timeout(20000),
    headers: { accept: "application/json", "user-agent": USER_AGENT },
  });
  if (response.status >= 300 && response.status < 400) {
    throw new Error("openapi_redirect_blocked");
  }
  if (!response.ok) throw new Error(`openapi_http_${response.status}`);
  const text = await response.text();
  return { doc: parseOpenApi(text), sourceUrl: response.url || url };
}

export async function loadOpenApiDocument(source, { fetchImpl = globalThis.fetch, fallback = true } = {}) {
  if (source) {
    if (/^https?:\/\//i.test(source)) {
      const loaded = await fetchOpenApi(source, fetchImpl);
      return { ...loaded, fallback: false, warning: null };
    }
    const text = await readFile(source, "utf8");
    return { doc: parseOpenApi(text), sourceUrl: pathToFileURL(source).href, fallback: false, warning: null };
  }
  try {
    const loaded = await fetchOpenApi(DEFAULT_OPENAPI_URL, fetchImpl);
    return { ...loaded, fallback: false, warning: null };
  } catch (error) {
    if (!fallback) throw error;
    return {
      doc: readBundledOpenApi(),
      sourceUrl: DEFAULT_OPENAPI_URL,
      fallback: true,
      warning: `Could not fetch ${DEFAULT_OPENAPI_URL} (${error.message || "fetch_failed"}). Using the bundled OpenAPI snapshot.`,
    };
  }
}

function resolveRef(doc, node, depth = 0) {
  if (!node || typeof node !== "object" || depth > 8) return node;
  if (typeof node.$ref !== "string" || !node.$ref.startsWith("#/")) return node;
  const parts = node.$ref.slice(2).split("/").map((part) => decodeURIComponent(part.replace(/~1/g, "/").replace(/~0/g, "~")));
  let current = doc;
  for (const part of parts) {
    if (!current || typeof current !== "object") return null;
    current = current[part];
  }
  return resolveRef(doc, current, depth + 1);
}

function resolveServer(server, documentUrl) {
  if (!server || typeof server.url !== "string" || server.url.includes("{")) return null;
  let parsed;
  try {
    parsed = new URL(server.url, documentUrl);
  } catch {
    return null;
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
  if (parsed.username || parsed.password) return null;
  return parsed.href;
}

function serverFor(doc, operation, pathItem, documentUrl) {
  const lists = [operation && operation.servers, pathItem && pathItem.servers, doc.servers];
  for (const list of lists) {
    if (!Array.isArray(list)) continue;
    for (const server of list) {
      const resolved = resolveServer(server, documentUrl);
      if (resolved) return resolved;
    }
  }
  if (documentUrl && /^https?:\/\//i.test(documentUrl)) return documentUrl;
  return null;
}

function priceHintOf(operation, route) {
  if (route === "/try" || route.startsWith("/try/")) return "free";
  const info = operation["x-payment-info"];
  const price = info && info.price;
  if (price && typeof price.amount === "string" && /^\d+(\.\d{1,6})?$/.test(price.amount)) {
    return `${price.amount} ${price.currency || "USD"}`;
  }
  if (operation.responses && operation.responses["402"]) return "402";
  return null;
}

function parametersOf(doc, pathItem, operation) {
  const merged = [...(pathItem && pathItem.parameters || []), ...(operation.parameters || [])];
  const out = [];
  for (const raw of merged) {
    const param = resolveRef(doc, raw);
    if (!param || typeof param.name !== "string") continue;
    if (param.in !== "query" && param.in !== "path" && param.in !== "header") continue;
    out.push({
      name: param.name,
      in: param.in,
      required: param.required === true || param.in === "path",
      schema: param.schema && typeof param.schema === "object" ? param.schema : { type: "string" },
      description: typeof param.description === "string" ? param.description : null,
    });
  }
  return out;
}

function requestSchema(doc, operation) {
  const body = operation.requestBody && resolveRef(doc, operation.requestBody);
  const json = body && body.content && body.content["application/json"];
  if (!json) return null;
  return {
    required: body.required === true,
    schema: json.schema ? resolveRef(doc, json.schema) : { type: "object" },
  };
}

function operationIdFor(method, route, operation, seen) {
  const base = String(operation.operationId || `${method}_${route}`).replace(/[^A-Za-z0-9_.-]+/g, "_").slice(0, 80) || "operation";
  let name = base;
  let count = 2;
  while (seen.has(name)) {
    name = `${base}_${count}`;
    count += 1;
  }
  seen.add(name);
  return name;
}

export function indexOpenApi(doc, documentUrl = DEFAULT_OPENAPI_URL) {
  if (!doc || typeof doc.openapi !== "string" || !doc.openapi.startsWith("3.")) {
    throw new Error("openapi_3_required");
  }
  const operations = [];
  const seen = new Set();
  const paths = doc.paths && typeof doc.paths === "object" ? doc.paths : {};
  for (const [route, pathItem] of Object.entries(paths)) {
    if (!pathItem || typeof pathItem !== "object" || !route.startsWith("/")) continue;
    for (const method of METHODS) {
      const operation = pathItem[method];
      if (!operation || typeof operation !== "object") continue;
      const serverUrl = serverFor(doc, operation, pathItem, documentUrl);
      if (!serverUrl) continue;
      const parameters = parametersOf(doc, pathItem, operation);
      const id = operationIdFor(method, route, operation, seen);
      const paid = Boolean(operation["x-payment-info"] || (operation.responses && operation.responses["402"]));
      const keyless = route === "/try" || route.startsWith("/try/");
      operations.push({
        operationId: id,
        method: method.toUpperCase(),
        path: route,
        summary: typeof operation.summary === "string" ? operation.summary : "",
        description: typeof operation.description === "string" ? operation.description : (typeof operation.summary === "string" ? operation.summary : ""),
        tags: Array.isArray(operation.tags) ? operation.tags.filter((tag) => typeof tag === "string") : [],
        parameters,
        requestBody: requestSchema(doc, operation),
        priceHint: priceHintOf(operation, route),
        paid,
        keyless,
        serverUrl,
      });
    }
  }
  const byId = new Map(operations.map((operation) => [operation.operationId, operation]));
  return { documentUrl, operations, byId };
}

function clampLimit(limit) {
  const number = Number(limit == null ? 20 : limit);
  if (!Number.isInteger(number)) return 20;
  return Math.min(50, Math.max(1, number));
}

export function searchEndpoints(index, { query = "", method, tag, limit } = {}) {
  const needle = String(query || "").trim().toLowerCase();
  const methodFilter = method ? String(method).toUpperCase() : null;
  const tagFilter = tag ? String(tag).toLowerCase() : null;
  const cap = clampLimit(limit);
  const hits = [];
  for (const operation of index.operations) {
    if (methodFilter && operation.method !== methodFilter) continue;
    if (tagFilter && !operation.tags.some((item) => item.toLowerCase() === tagFilter)) continue;
    if (needle) {
      const haystack = [operation.operationId, operation.path, operation.summary, operation.description, ...operation.tags]
        .join("\n")
        .toLowerCase();
      if (!haystack.includes(needle)) continue;
    }
    hits.push({
      operationId: operation.operationId,
      method: operation.method,
      path: operation.path,
      summary: operation.summary,
      priceHint: operation.priceHint,
    });
    if (hits.length >= cap) break;
  }
  return hits;
}

function findOperation(index, { operationId, method, path } = {}) {
  const wantedMethod = method ? String(method).toUpperCase() : null;
  const wantedPath = typeof path === "string" ? path : null;
  if (operationId) {
    const found = index.byId.get(operationId)
      || index.operations.find((operation) => operation.operationId.toLowerCase() === String(operationId).toLowerCase());
    if (!found) return { error: "unknown_operation" };
    if (wantedMethod && found.method !== wantedMethod) return { error: "method_mismatch" };
    if (wantedPath && found.path !== wantedPath) return { error: "path_mismatch" };
    return { operation: found };
  }
  if (wantedPath && wantedMethod) {
    const found = index.operations.find((operation) => operation.method === wantedMethod && operation.path === wantedPath);
    return found ? { operation: found } : { error: "unknown_operation" };
  }
  if (wantedPath) {
    const found = index.operations.filter((operation) => operation.path === wantedPath);
    if (found.length === 1) return { operation: found[0] };
    if (found.length > 1) return { error: "method_required" };
  }
  return { error: "unknown_operation" };
}

function exampleValue(schema) {
  if (!schema || typeof schema !== "object") return "value";
  if (schema.example != null) return schema.example;
  if (schema.default != null) return schema.default;
  if (schema.enum && schema.enum.length) return schema.enum[0];
  if (schema.type === "integer" || schema.type === "number") return 1;
  if (schema.type === "boolean") return true;
  return "value";
}

function joinServer(serverUrl, route) {
  const base = serverUrl.endsWith("/") ? serverUrl : `${serverUrl}/`;
  const relative = route.startsWith("/") ? route.slice(1) : route;
  return new URL(relative, base);
}

function describePayment(operation) {
  if (operation.keyless) {
    return {
      mode: "keyless",
      priceHint: operation.priceHint,
      headers: [],
      note: "This /try route does not need a wallet or a payment header.",
    };
  }
  return {
    mode: operation.paid ? "x402" : "http",
    priceHint: operation.priceHint,
    headers: ["X-Credits-Token", "PAYMENT-REQUIRED", "WWW-Authenticate"],
    note: "Send X-Credits-Token or SAMEDAYDESK_CREDITS_TOKEN to skip the wallet. Otherwise a 402 is quoted in dry-run, and --pay settles only after Spend Guard allows the host, payee, and USD caps.",
  };
}

export function describeEndpoint(index, selector) {
  const found = findOperation(index, selector || {});
  if (!found.operation) return { error: found.error || "unknown_operation" };
  const operation = found.operation;
  const url = joinServer(operation.serverUrl, operation.path);
  const query = {};
  for (const param of operation.parameters) {
    if (param.in === "query") query[param.name] = exampleValue(param.schema);
    if (param.in === "path") {
      url.pathname = url.pathname.replaceAll(`{${param.name}}`, encodeURIComponent(String(exampleValue(param.schema))));
    }
  }
  const body = operation.requestBody ? exampleBody(operation.requestBody.schema) : null;
  const curlBody = body == null ? "" : ` -H 'content-type: application/json' --data '${JSON.stringify(body)}'`;
  return {
    operationId: operation.operationId,
    method: operation.method,
    path: operation.path,
    summary: operation.summary,
    description: operation.description,
    parameters: operation.parameters.map((param) => ({
      name: param.name,
      in: param.in,
      required: param.required,
      schema: param.schema,
    })),
    requestBody: operation.requestBody,
    payment: describePayment(operation),
    example: {
      curl: `curl -sS -X ${operation.method}${curlBody} '${url.toString()}'`,
      json: {
        method: operation.method,
        url: url.toString(),
        query,
        body,
        headers: operation.keyless ? {} : { "X-Credits-Token": "<token>" },
      },
    },
  };
}

function exampleBody(schema) {
  if (!schema || typeof schema !== "object") return {};
  if (schema.example && typeof schema.example === "object") return schema.example;
  const properties = schema.properties && typeof schema.properties === "object" ? schema.properties : {};
  const body = {};
  for (const [key, value] of Object.entries(properties)) body[key] = exampleValue(value);
  return body;
}

function isSafePathValue(value) {
  const text = String(value);
  if (!text || text.length > 256) return false;
  if (/[\0\r\n\\/@?#\s]/.test(text)) return false;
  if (text.includes("..") || text.includes(":") || text.includes("%")) return false;
  return true;
}

function buildCallUrl(operation, query) {
  const input = query && typeof query === "object" && !Array.isArray(query) ? query : {};
  let route = operation.path;
  const used = new Set();
  for (const param of operation.parameters) {
    if (param.in !== "path") continue;
    if (input[param.name] == null) return { error: "missing_path_param", name: param.name };
    if (!isSafePathValue(input[param.name])) return { error: "path_escape", name: param.name };
    route = route.replaceAll(`{${param.name}}`, encodeURIComponent(String(input[param.name])));
    used.add(param.name);
  }
  if (route.includes("{") || route.includes("..") || route.includes("://") || route.includes("@")) {
    return { error: "path_escape" };
  }
  const queryNames = new Set(operation.parameters.filter((param) => param.in === "query").map((param) => param.name));
  for (const param of operation.parameters) {
    if (param.in === "query" && param.required && (input[param.name] == null || input[param.name] === "")) {
      return { error: "missing_query", name: param.name };
    }
  }
  for (const key of Object.keys(input)) {
    if (used.has(key)) continue;
    if (!queryNames.has(key)) return { error: "unknown_query", name: key };
  }
  let url;
  try {
    url = joinServer(operation.serverUrl, route);
  } catch {
    return { error: "host_escape" };
  }
  const server = new URL(operation.serverUrl);
  if (url.origin !== server.origin) return { error: "host_escape" };
  if (url.username || url.password) return { error: "host_escape" };
  for (const [key, value] of Object.entries(input)) {
    if (used.has(key) || value == null) continue;
    if (typeof value === "object") return { error: "invalid_query", name: key };
    url.searchParams.set(key, String(value));
  }
  if (url.origin !== server.origin) return { error: "host_escape" };
  return { url, server };
}

function headerValueOf(headers, name) {
  if (!headers || typeof headers !== "object") return null;
  const want = name.toLowerCase();
  for (const [key, value] of Object.entries(headers)) {
    if (String(key).toLowerCase() === want && typeof value === "string") return value;
  }
  return null;
}

function cleanToken(value) {
  if (typeof value !== "string") return null;
  const text = value.trim();
  if (!text || text.length > 4096 || /[\r\n]/.test(text)) return null;
  return text;
}

function collectHeaders(userHeaders, credits) {
  const headers = { accept: "application/json", "user-agent": USER_AGENT };
  if (credits) headers["x-credits-token"] = credits;
  if (!userHeaders || typeof userHeaders !== "object" || Array.isArray(userHeaders)) return { headers };
  for (const [name, value] of Object.entries(userHeaders)) {
    const key = String(name).toLowerCase();
    if (key === "x-credits-token") continue;
    if (BLOCKED_REQUEST_HEADERS.has(key) || !ALLOWED_REQUEST_HEADERS.has(key)) {
      return { error: "header_rejected", header: key };
    }
    if (typeof value !== "string" || value.length === 0 || value.length > 4096 || /[\r\n]/.test(value)) {
      return { error: "header_rejected", header: key };
    }
    headers[key] = value;
  }
  return { headers };
}

function receipt(partial) {
  return {
    mode: partial.mode || "rejected",
    paid: partial.paid === true,
    protocol: partial.protocol || null,
    priceUsd: partial.priceUsd || null,
    payTo: partial.payTo || null,
    host: partial.host || null,
    path: partial.path || null,
    reason: partial.reason || null,
  };
}

function responseHeaders(headers) {
  const out = {};
  if (!headers || typeof headers.forEach !== "function") return out;
  headers.forEach((value, key) => {
    const name = String(key).toLowerCase();
    if (!SAFE_RESPONSE_HEADERS.has(name)) return;
    if (typeof value !== "string" || value.length > 512) return;
    out[name] = value;
  });
  return out;
}

async function readCapped(response, limit) {
  const reader = response.body && response.body.getReader ? response.body.getReader() : null;
  if (!reader) {
    const text = typeof response.text === "function" ? await response.text() : "";
    return { overflow: Buffer.byteLength(text) > limit, text: text.slice(0, limit) };
  }
  const chunks = [];
  let total = 0;
  while (true) {
    const step = await reader.read();
    if (step.done) break;
    total += step.value.byteLength;
    if (total > limit) {
      await reader.cancel().catch(() => {});
      return { overflow: true, text: "" };
    }
    chunks.push(step.value);
  }
  const bytes = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return { overflow: false, text: new TextDecoder("utf-8", { fatal: false }).decode(bytes) };
}

function asData(text, contentType) {
  if (String(contentType || "").includes("json")) {
    try {
      return JSON.parse(text);
    } catch {
      return text;
    }
  }
  return text;
}

async function fetchOnce(url, method, headers, body, timeoutMs, fetchImpl) {
  return fetchImpl(url, {
    method,
    headers,
    body,
    redirect: "manual",
    signal: AbortSignal.timeout(timeoutMs),
  });
}

export async function callEndpoint(index, args, ctx) {
  const input = args && typeof args === "object" ? args : {};
  const found = findOperation(index, input);
  if (!found.operation) {
    return {
      isError: true,
      body: { error: found.error || "unknown_operation", status: null, headers: {}, data: null, spendReceipt: null },
    };
  }
  const operation = found.operation;
  const built = buildCallUrl(operation, input.query);
  if (built.error) {
    return {
      isError: true,
      body: {
        error: built.error,
        status: null,
        headers: {},
        data: null,
        spendReceipt: receipt({ mode: "rejected", reason: built.error, path: operation.path }),
      },
    };
  }
  if (ctx.guard && typeof ctx.guard.hostAllowed === "function" && !ctx.guard.hostAllowed(built.url.hostname)) {
    return {
      isError: true,
      body: {
        error: "host_denied",
        status: null,
        headers: {},
        data: null,
        spendReceipt: receipt({ mode: "rejected", reason: "host_denied", host: built.url.hostname, path: built.url.pathname }),
      },
    };
  }
  const env = ctx.env || {};
  const headerTokenRaw = headerValueOf(input.headers, "x-credits-token");
  let token = null;
  if (headerTokenRaw != null) {
    token = cleanToken(headerTokenRaw);
    if (!token) {
      return {
        isError: true,
        body: { error: "header_rejected", status: null, headers: {}, data: null, spendReceipt: receipt({ mode: "rejected", reason: "header_rejected", host: built.url.hostname, path: built.url.pathname }) },
      };
    }
  } else if (env.SAMEDAYDESK_CREDITS_TOKEN) {
    token = cleanToken(env.SAMEDAYDESK_CREDITS_TOKEN);
    if (!token) {
      return {
        isError: true,
        body: { error: "header_rejected", status: null, headers: {}, data: null, spendReceipt: receipt({ mode: "rejected", reason: "header_rejected", host: built.url.hostname, path: built.url.pathname }) },
      };
    }
  }
  const headerResult = collectHeaders(input.headers, token);
  if (headerResult.error) {
    return {
      isError: true,
      body: {
        error: "header_rejected",
        header: headerResult.header || null,
        status: null,
        headers: {},
        data: null,
        spendReceipt: receipt({ mode: "rejected", reason: "header_rejected", host: built.url.hostname, path: built.url.pathname }),
      },
    };
  }
  let requestBody = null;
  if (input.body != null) {
    if (!operation.requestBody || operation.method === "GET" || operation.method === "HEAD") {
      return {
        isError: true,
        body: { error: "unexpected_body", status: null, headers: {}, data: null, spendReceipt: receipt({ mode: "rejected", reason: "unexpected_body", host: built.url.hostname, path: built.url.pathname }) },
      };
    }
    requestBody = JSON.stringify(input.body);
    if (!headerResult.headers["content-type"]) headerResult.headers["content-type"] = "application/json";
  } else if (operation.requestBody && operation.requestBody.required) {
    return {
      isError: true,
      body: { error: "missing_body", status: null, headers: {}, data: null, spendReceipt: receipt({ mode: "rejected", reason: "missing_body", host: built.url.hostname, path: built.url.pathname }) },
    };
  }
  const fetchImpl = ctx.fetchImpl || globalThis.fetch;
  const timeoutMs = ctx.timeoutMs || 30000;
  const limit = Math.min(8_000_000, Math.max(ctx.byteCeiling || 1_048_576, 1));
  let response;
  try {
    response = await fetchOnce(built.url, operation.method, headerResult.headers, requestBody, timeoutMs, fetchImpl);
  } catch (error) {
    return {
      isError: true,
      body: { error: "request_failed", detail: error.message || "request_failed", status: null, headers: {}, data: null, spendReceipt: receipt({ mode: "rejected", reason: "request_failed", host: built.url.hostname, path: built.url.pathname }) },
    };
  }
  if (response.status >= 300 && response.status < 400) {
    await response.body?.cancel?.().catch(() => {});
    const blocked = receipt({ mode: "rejected", reason: "redirect_blocked", host: built.url.hostname, path: built.url.pathname });
    appendReceipt({ tool: "call_endpoint", outcome: "rejected", reason: "redirect_blocked", host: built.url.hostname, path: built.url.pathname }, env);
    return { isError: true, body: { error: "redirect_blocked", status: response.status, headers: {}, data: null, spendReceipt: blocked } };
  }
  const paying = ctx.pay === true && input.dryRun !== true;
  const skipWallet = operation.keyless || Boolean(token);
  if (skipWallet || response.status !== 402) {
    const read = await readCapped(response, limit);
    if (read.overflow) {
      return { isError: true, body: { error: "response_over_ceiling", status: response.status, headers: responseHeaders(response.headers), data: null, spendReceipt: receipt({ mode: "rejected", reason: "response_over_ceiling", host: built.url.hostname, path: built.url.pathname }) } };
    }
    const mode = operation.keyless ? "keyless" : (token ? "credits" : "fetched");
    const failed = response.status >= 400;
    const reason = token && response.status === 402 ? "credits_rejected" : null;
    const spend = receipt({ mode: failed ? "rejected" : mode, reason, host: built.url.hostname, path: built.url.pathname });
    appendReceipt({ tool: "call_endpoint", outcome: spend.mode, reason, host: built.url.hostname, path: built.url.pathname, priceUsd: "0" }, env);
    return {
      isError: failed,
      body: {
        status: response.status,
        headers: responseHeaders(response.headers),
        data: asData(read.text, response.headers.get("content-type")),
        spendReceipt: spend,
        ...(reason ? { error: reason } : {}),
      },
    };
  }
  const paymentRequired = response.headers.get("payment-required") || response.headers.get("x-payment-required");
  const wwwAuthenticate = response.headers.get("www-authenticate");
  await readCapped(response, 65536);
  const inspection = inspectPaymentChallenge({ paymentRequired, wwwAuthenticate });
  const baseReceipt = {
    host: built.url.hostname,
    path: built.url.pathname,
    protocol: inspection.protocol,
    priceUsd: inspection.parsed && inspection.parsed.offer ? inspection.parsed.offer.priceUsd : null,
    payTo: inspection.parsed && inspection.parsed.offer ? inspection.parsed.offer.payTo : null,
  };
  if (!inspection.ok) {
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason: inspection.reason || "malformed_header" });
    appendReceipt({ tool: "call_endpoint", outcome: "rejected", reason: spend.reason, host: spend.host, path: spend.path }, env);
    return { isError: true, body: { error: spend.reason, status: 402, headers: {}, data: null, spendReceipt: spend } };
  }
  const guardInput = {
    amountUsdMicros: inspection.parsed.offer.priceUsdMicros,
    host: built.url.hostname,
    recipient: inspection.parsed.offer.payTo,
  };
  if (!paying) {
    const guard = ctx.guard.evaluate(guardInput);
    const spend = receipt({ ...baseReceipt, mode: "dry-run", reason: guard.ok ? null : guard.reason });
    appendReceipt({ tool: "call_endpoint", outcome: "quoted", host: spend.host, path: spend.path, priceUsd: spend.priceUsd, payTo: spend.payTo, protocol: spend.protocol }, env);
    return {
      isError: false,
      body: {
        status: 402,
        headers: {},
        data: null,
        guard,
        spendReceipt: spend,
      },
    };
  }
  const reservation = ctx.guard.reserve(guardInput);
  if (!reservation.ok) {
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason: reservation.reason });
    appendReceipt({ tool: "call_endpoint", outcome: "rejected", reason: reservation.reason, host: spend.host, path: spend.path, priceUsd: spend.priceUsd, payTo: spend.payTo }, env);
    return { isError: true, body: { error: reservation.reason, status: 402, headers: {}, data: null, guard: reservation, spendReceipt: spend } };
  }
  let paymentHeaders;
  try {
    paymentHeaders = await createGuardedPaymentHeaders({
      approved: true,
      protocol: inspection.protocol,
      official: inspection.official,
      parsed: inspection.parsed,
      challenge: paymentRequired || wwwAuthenticate,
      resourceUrl: built.url.toString(),
      signer: ctx.signer,
    });
  } catch (error) {
    ctx.guard.release(reservation.id);
    const reason = error.code || "signer_failed";
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason });
    appendReceipt({ tool: "call_endpoint", outcome: "rejected", reason, host: spend.host, path: spend.path, priceUsd: spend.priceUsd }, env);
    return { isError: true, body: { error: reason === "spend_guard" ? "spend_guard" : "signer_failed", status: 402, headers: {}, data: null, spendReceipt: spend } };
  }
  if (!paymentHeaders || !Object.keys(paymentHeaders).length) {
    ctx.guard.release(reservation.id);
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason: "signer_headers_missing" });
    return { isError: true, body: { error: "signer_headers_missing", status: 402, headers: {}, data: null, spendReceipt: spend } };
  }
  let paid;
  try {
    paid = await fetchOnce(built.url, operation.method, { ...headerResult.headers, ...paymentHeaders }, requestBody, timeoutMs, fetchImpl);
  } catch (error) {
    ctx.guard.release(reservation.id);
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason: "paid_request_failed" });
    return { isError: true, body: { error: "paid_request_failed", detail: error.message || "paid_request_failed", status: null, headers: {}, data: null, spendReceipt: spend } };
  }
  if (paid.status >= 300 && paid.status < 400) {
    ctx.guard.release(reservation.id);
    await paid.body?.cancel?.().catch(() => {});
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason: "redirect_blocked" });
    return { isError: true, body: { error: "redirect_blocked", status: paid.status, headers: {}, data: null, spendReceipt: spend } };
  }
  if (paid.status !== 200) {
    ctx.guard.release(reservation.id);
    const read = await readCapped(paid, Math.min(limit, 65536));
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason: "paid_status" });
    return { isError: true, body: { error: "paid_status", status: paid.status, headers: responseHeaders(paid.headers), data: read.overflow ? null : asData(read.text, paid.headers.get("content-type")), spendReceipt: spend } };
  }
  const read = await readCapped(paid, limit);
  if (read.overflow) {
    ctx.guard.release(reservation.id);
    const spend = receipt({ ...baseReceipt, mode: "rejected", reason: "response_over_ceiling" });
    return { isError: true, body: { error: "response_over_ceiling", status: 200, headers: {}, data: null, spendReceipt: spend } };
  }
  ctx.guard.commit(reservation.id);
  const spend = receipt({ ...baseReceipt, mode: "settled", paid: true });
  appendReceipt({ tool: "call_endpoint", outcome: "settled", host: spend.host, path: spend.path, priceUsd: spend.priceUsd, payTo: spend.payTo, protocol: spend.protocol }, env);
  return {
    isError: false,
    body: {
      status: 200,
      headers: responseHeaders(paid.headers),
      data: asData(read.text, paid.headers.get("content-type")),
      spendReceipt: spend,
    },
  };
}

function toolText(isError, body) {
  return { isError, text: JSON.stringify(body) };
}

export function createThreeTools(index) {
  return [
    {
      name: "search_endpoints",
      description: "Search the loaded OpenAPI document. Returns operationId, method, path, summary, and priceHint.",
      inputSchema: SEARCH_SCHEMA,
      transport: "facade",
      readOnlyHint: true,
      invoke(args) {
        return toolText(false, searchEndpoints(index, args || {}));
      },
    },
    {
      name: "describe_endpoint",
      description: "Describe one OpenAPI operation, including parameters, the JSON body, payment headers, and an example call.",
      inputSchema: DESCRIBE_SCHEMA,
      transport: "facade",
      readOnlyHint: true,
      invoke(args) {
        const body = describeEndpoint(index, args || {});
        return toolText(Boolean(body.error), body);
      },
    },
    {
      name: "call_endpoint",
      description: "Call one operation on the OpenAPI server. Keyless /try routes and X-Credits-Token skip the wallet. A 402 is quoted unless --pay is set, and Spend Guard runs before any signer.",
      inputSchema: CALL_SCHEMA,
      transport: "facade",
      readOnlyHint: false,
      invoke(args, ctx) {
        return callEndpoint(index, args || {}, ctx).then((result) => toolText(result.isError, result.body));
      },
    },
  ];
}
