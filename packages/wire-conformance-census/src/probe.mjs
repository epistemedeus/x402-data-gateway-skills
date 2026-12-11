// SPDX-License-Identifier: MIT
// Read-only wire probes. GET, HEAD, and OPTIONS, plus initialize and tools/list.
// No payment and no tool invocation.

import http from "node:http";
import https from "node:https";
import { brotliDecompressSync, gunzipSync, inflateSync } from "node:zlib";
import { LookupError, SsrfError, assertPublicUrl, defaultLookup, nextUrl } from "./ssrf.mjs";

export const PROBE_USER_AGENT = "neomorphic-conformance-probe/1.0 (contact@neomorphic.io)";
export const QA_HEADER_NAME = "X-Pilot-QA";
export const QA_HEADER_VALUE = "1";
export const VALUE_PASS_MAX = 6500;
export const VALUE_OVERFLOW = 8192;
export const HEADER_BLOCK_MAX = 8192;
export const REQUEST_TIMEOUT_MS = 6000;
export const MAX_BODY_BYTES = 131072;
export const MAX_REDIRECTS = 2;
export const DEFAULT_CONCURRENCY = 24;

const FAILURE_CODES = [
  "a2a_invalid_or_missing_card",
  "cors_missing_payment_required",
  "mcp_missing_readonly_hint",
  "sep2127_missing_ai_catalog",
  "sep2127_missing_canonical_server_card",
  "x402_header_over_6500",
  "x402_header_overflow_8192",
  "x402_missing_bazaar_extension",
];

export function probeHeaders(extra = {}) {
  return {
    ...extra,
    "User-Agent": PROBE_USER_AGENT,
    [QA_HEADER_NAME]: QA_HEADER_VALUE,
    "Accept-Encoding": "identity",
  };
}

function headerValues(rawHeaders, name) {
  const want = name.toLowerCase();
  const values = [];
  for (let i = 0; i < rawHeaders.length; i += 2) {
    if (String(rawHeaders[i]).toLowerCase() === want) values.push(String(rawHeaders[i + 1]));
  }
  return values;
}

function hasToken(rawHeaders, name, token) {
  const want = token.toLowerCase();
  for (const value of headerValues(rawHeaders, name)) {
    for (const part of value.split(",")) {
      if (part.trim().toLowerCase() === want) return true;
    }
  }
  return false;
}

function mediaType(rawHeaders) {
  const value = headerValues(rawHeaders, "content-type")[0] || "";
  return value.split(";", 1)[0].trim().toLowerCase();
}

function headerBlockBytes(statusCode, statusMessage, httpVersion, rawHeaders) {
  let total = Buffer.byteLength(`HTTP/${httpVersion} ${statusCode} ${statusMessage}\r\n`);
  for (let i = 0; i < rawHeaders.length; i += 2) {
    total += Buffer.byteLength(`${rawHeaders[i]}: ${rawHeaders[i + 1]}\r\n`);
  }
  return total + 2;
}

function decodeBody(buffer, rawHeaders) {
  const encoding = (headerValues(rawHeaders, "content-encoding")[0] || "").toLowerCase();
  try {
    if (encoding.includes("gzip")) return gunzipSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
    if (encoding.includes("br")) return brotliDecompressSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
    if (encoding.includes("deflate")) return inflateSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
  } catch {
    return buffer;
  }
  return buffer;
}

function parsePayload(buffer, rawHeaders) {
  const text = decodeBody(buffer, rawHeaders).toString("utf8");
  const type = mediaType(rawHeaders);
  if (type === "text/event-stream" || text.includes("\ndata:") || text.startsWith("data:")) {
    const parts = [];
    for (const line of text.split(/\r?\n/)) {
      if (line.startsWith("data:")) parts.push(line.slice(5).trimStart());
    }
    for (const part of parts) {
      try {
        const parsed = JSON.parse(part);
        if (parsed && typeof parsed === "object") return parsed;
      } catch {
        // try the next event
      }
    }
  }
  try {
    const parsed = JSON.parse(text);
    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

function readBody(res, max) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    let capped = false;
    let settled = false;
    const finish = (error, buf) => {
      if (settled) return;
      settled = true;
      if (error) reject(error);
      else resolve({ buffer: buf, capped });
    };
    res.on("data", (chunk) => {
      size += chunk.length;
      if (size > max) {
        capped = true;
        const keep = chunk.length - (size - max);
        if (keep > 0) chunks.push(chunk.subarray(0, keep));
        res.destroy();
        finish(null, Buffer.concat(chunks));
        return;
      }
      chunks.push(chunk);
    });
    res.on("end", () => finish(null, Buffer.concat(chunks)));
    res.on("error", (error) => finish(error));
  });
}

function rawRequest(checked, options) {
  const method = options.method || "GET";
  if (!["GET", "HEAD", "OPTIONS", "POST"].includes(method)) {
    return Promise.reject(new Error("refused_method"));
  }
  if (method === "POST" && options.allowPost !== true) {
    return Promise.reject(new Error("refused_post"));
  }
  const url = checked.url;
  const address = checked.addresses[0];
  const lib = url.protocol === "http:" ? http : https;
  const headers = probeHeaders(options.headers || {});
  headers.Host = url.host;
  if (options.body) headers["Content-Length"] = String(Buffer.byteLength(options.body));
  const timeoutMs = options.timeoutMs || REQUEST_TIMEOUT_MS;
  return new Promise((resolve, reject) => {
    const req = lib.request({
      agent: false,
      protocol: url.protocol,
      host: address.address,
      family: address.family,
      servername: url.protocol === "https:" ? url.hostname : undefined,
      port: url.port || (url.protocol === "https:" ? 443 : 80),
      method,
      path: `${url.pathname || "/"}${url.search}`,
      headers,
      rejectUnauthorized: true,
    });
    const timer = setTimeout(() => {
      req.destroy(Object.assign(new Error("timeout"), { code: "ETIMEOUT" }));
    }, timeoutMs);
    const fail = (error) => {
      clearTimeout(timer);
      reject(error);
    };
    req.on("error", fail);
    req.on("response", (res) => {
      readBody(res, options.maxBody || MAX_BODY_BYTES).then(
        ({ buffer, capped }) => {
          clearTimeout(timer);
          resolve({
            statusCode: res.statusCode || 0,
            statusMessage: res.statusMessage || "",
            httpVersion: res.httpVersion || "1.1",
            rawHeaders: res.rawHeaders || [],
            body: buffer,
            capped,
          });
        },
        fail,
      );
    });
    req.end(options.body);
  });
}

export async function requestPublic(input, options = {}) {
  let current = input instanceof URL ? new URL(input.href) : new URL(input);
  let method = options.method || "GET";
  let body = options.body;
  let hops = 0;
  const maxRedirects = options.maxRedirects ?? MAX_REDIRECTS;
  while (true) {
    const checked = await assertPublicUrl(current, options);
    const response = await rawRequest(checked, { ...options, method, body });
    const location = headerValues(response.rawHeaders, "location")[0];
    const redirect = [301, 302, 303, 307, 308].includes(response.statusCode);
    const canFollow = method === "GET" || method === "HEAD" || response.statusCode === 307 || response.statusCode === 308;
    if (!redirect || !location || hops >= maxRedirects || !canFollow) {
      return { ...response, redirects: hops, finalUrl: current };
    }
    const next = nextUrl(current, location);
    hops += 1;
    if (response.statusCode === 303) {
      method = "GET";
      body = undefined;
    }
    current = next;
  }
}

function classifyTransport(error) {
  if (error instanceof SsrfError) return "ssrf_blocked";
  if (error instanceof LookupError) return "dns_unresolved";
  const code = String(error?.code || "");
  const message = String(error?.message || "");
  if (code === "ETIMEOUT" || /timeout/i.test(message)) return "timeout";
  if (/CERT|TLS|SSL|ERR_SSL|EPROTO/.test(code) || /certificate|tls|ssl/i.test(message)) return "tls_failed";
  return "connect_failed";
}

function unreachable(target, outcome, started) {
  return {
    url: target.url,
    protocol: target.protocol,
    statusCode: 0,
    verdict: "unreachable",
    failureCodes: [],
    outcome,
    metrics: { elapsed_ms: Date.now() - started },
  };
}

function decodePayment(value) {
  if (!value) return { encoding: -1, bazaar: -1, accepts: -1, version: -1 };
  const text = value.trim();
  const tryJson = (raw, encoding) => {
    try {
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        return { encoding: 0, bazaar: -1, accepts: -1, version: -1 };
      }
      const bazaar = parsed.extensions && Object.prototype.hasOwnProperty.call(parsed.extensions, "bazaar");
      const accepts = Array.isArray(parsed.accepts) ? parsed.accepts.length : -1;
      const version = Number.isInteger(parsed.x402Version) ? parsed.x402Version : -1;
      return { encoding, bazaar: bazaar ? 1 : 0, accepts, version };
    } catch {
      return null;
    }
  };
  if (text.startsWith("{")) {
    return tryJson(text, 2) || { encoding: 0, bazaar: -1, accepts: -1, version: -1 };
  }
  try {
    const decoded = Buffer.from(text, "base64").toString("utf8");
    if (!decoded || decoded.includes("\uFFFD")) {
      return { encoding: 0, bazaar: -1, accepts: -1, version: -1 };
    }
    return tryJson(decoded, 1) || { encoding: 0, bazaar: -1, accepts: -1, version: -1 };
  } catch {
    return { encoding: 0, bazaar: -1, accepts: -1, version: -1 };
  }
}

function paymentFacts(response) {
  const values = headerValues(response.rawHeaders, "payment-required");
  let chosen = "";
  let chosenBytes = -1;
  for (const value of values) {
    const bytes = Buffer.byteLength(value);
    if (bytes > chosenBytes) {
      chosen = value;
      chosenBytes = bytes;
    }
  }
  const present = chosenBytes >= 0 ? 1 : 0;
  const decoded = present ? decodePayment(chosen) : { encoding: -1, bazaar: -1, accepts: -1, version: -1 };
  const acao = headerValues(response.rawHeaders, "access-control-allow-origin");
  return {
    http_402: response.statusCode === 402 ? 1 : 0,
    payment_required_present: present,
    payment_required_value_bytes: present ? chosenBytes : -1,
    payment_required_line_bytes: present ? chosenBytes + 20 : -1,
    header_block_bytes: headerBlockBytes(response.statusCode, response.statusMessage, response.httpVersion, response.rawHeaders),
    encoding: decoded.encoding,
    bazaar_present: decoded.bazaar,
    accepts_count: decoded.accepts,
    x402_version: decoded.version,
    acao_present: acao.some((value) => value.trim().length > 0) ? 1 : 0,
    expose_payment_required: hasToken(response.rawHeaders, "access-control-expose-headers", "payment-required") ? 1 : 0,
    redirect_hops: response.redirects || 0,
  };
}

function judgeX402(metrics) {
  const codes = [];
  if (metrics.payment_required_present === 1) {
    if (metrics.payment_required_value_bytes > VALUE_OVERFLOW || metrics.header_block_bytes > HEADER_BLOCK_MAX) {
      codes.push("x402_header_overflow_8192");
    } else if (metrics.payment_required_value_bytes > VALUE_PASS_MAX) {
      codes.push("x402_header_over_6500");
    }
  }
  if (metrics.http_402 === 1 && (metrics.expose_payment_required !== 1 || metrics.acao_present !== 1)) {
    codes.push("cors_missing_payment_required");
  }
  if (metrics.http_402 === 1 && (metrics.encoding === 1 || metrics.encoding === 2) && metrics.bazaar_present !== 1) {
    codes.push("x402_missing_bazaar_extension");
  }
  codes.sort();
  const hard = codes.filter((code) => code !== "x402_header_over_6500");
  const shaped = metrics.http_402 === 1
    && metrics.payment_required_present === 1
    && (metrics.encoding === 1 || metrics.encoding === 2)
    && metrics.acao_present === 1
    && metrics.expose_payment_required === 1
    && metrics.bazaar_present === 1
    && metrics.header_block_bytes <= HEADER_BLOCK_MAX
    && metrics.payment_required_value_bytes <= VALUE_OVERFLOW;
  if (shaped && hard.length === 0 && codes.includes("x402_header_over_6500")) {
    return { verdict: "warn", failureCodes: codes };
  }
  if (shaped && codes.length === 0 && metrics.payment_required_value_bytes <= VALUE_PASS_MAX) {
    return { verdict: "pass", failureCodes: codes };
  }
  return { verdict: "fail", failureCodes: codes };
}

function cardFacts(response) {
  const type = mediaType(response.rawHeaders);
  const body = parsePayload(response.body, response.rawHeaders);
  const schemaOk = Boolean(
    body
    && typeof body.$schema === "string"
    && body.$schema.length > 0
    && typeof body.name === "string"
    && body.name.length > 0
    && Array.isArray(body.remotes)
    && body.remotes.length > 0,
  );
  const etag = headerValues(response.rawHeaders, "etag").some((value) => value.trim().length > 0);
  const acao = headerValues(response.rawHeaders, "access-control-allow-origin");
  const star = acao.length > 0 && acao.every((value) => value.trim() === "*");
  const mediaOk = type === "application/mcp-server-card+json";
  const status = response.statusCode || 0;
  return {
    server_card_status: status,
    server_card_media_ok: mediaOk ? 1 : 0,
    server_card_schema_ok: schemaOk ? 1 : 0,
    server_card_etag: etag ? 1 : 0,
    server_card_acao_star: star ? 1 : 0,
    server_card_ok: status === 200 && mediaOk && schemaOk && etag && star ? 1 : 0,
  };
}

function catalogFacts(response) {
  const type = mediaType(response.rawHeaders);
  const body = parsePayload(response.body, response.rawHeaders);
  const entries = body && Array.isArray(body.entries) ? body.entries.length : -1;
  const shape = Boolean(body && typeof body.specVersion === "string" && body.specVersion.length > 0 && entries >= 0);
  const mediaOk = type === "application/ai-catalog+json";
  const status = response.statusCode || 0;
  return {
    catalog_status: status,
    catalog_media_ok: mediaOk ? 1 : 0,
    catalog_entries: entries,
    catalog_ok: status === 200 && mediaOk && shape ? 1 : 0,
  };
}

function legacyFacts(response) {
  return {
    legacy_status: response.statusCode || 0,
    legacy_media_ok: mediaType(response.rawHeaders) === "application/mcp-server-card+json" ? 1 : 0,
  };
}

function toolFacts(response) {
  const body = parsePayload(response.body, response.rawHeaders);
  const tools = body && body.result && Array.isArray(body.result.tools) ? body.result.tools : null;
  if (!tools || body.error) {
    return { tools_list_status: response.statusCode || 0, tools_list_ok: 0, tools: 0, tools_missing_hint: 0, tools_with_hint: 0 };
  }
  let missing = 0;
  let present = 0;
  for (const tool of tools) {
    const hint = tool && tool.annotations ? tool.annotations.readOnlyHint : undefined;
    if (typeof hint === "boolean") present += 1;
    else missing += 1;
  }
  return {
    tools_list_status: response.statusCode || 0,
    tools_list_ok: 1,
    tools: tools.length,
    tools_missing_hint: missing,
    tools_with_hint: present,
  };
}

function initializeFacts(response) {
  const body = parsePayload(response.body, response.rawHeaders);
  const result = body && body.result && typeof body.result === "object" ? body.result : null;
  const ok = (response.statusCode === 200 || response.statusCode === 202) && result && !body.error;
  const version = result && typeof result.protocolVersion === "string" ? result.protocolVersion : "";
  return {
    initialize_status: response.statusCode || 0,
    initialize_ok: ok ? 1 : 0,
    protocol_match: ok && version === "2025-11-25" ? 1 : 0,
    canListTools: Boolean(ok),
  };
}

function judgeMcp(metrics) {
  const codes = [];
  if (metrics.server_card_ok !== 1) codes.push("sep2127_missing_canonical_server_card");
  if (metrics.catalog_ok !== 1) codes.push("sep2127_missing_ai_catalog");
  if (metrics.tools > 0 && metrics.tools_missing_hint > 0) codes.push("mcp_missing_readonly_hint");
  codes.sort();
  if (codes.length === 0 && metrics.initialize_ok === 1) return { verdict: "pass", failureCodes: codes };
  return { verdict: "fail", failureCodes: codes };
}

function agentFacts(response) {
  const body = parsePayload(response.body, response.rawHeaders);
  const ok = response.statusCode === 200
    && body
    && typeof body.name === "string"
    && body.name.length > 0
    && (typeof body.url === "string" || (body.supportedInterfaces && typeof body.supportedInterfaces === "object"))
    && Array.isArray(body.skills);
  return {
    agent_card_status: response.statusCode || 0,
    agent_card_ok: ok ? 1 : 0,
  };
}

function paymentChallenge(rawHeaders) {
  return headerValues(rawHeaders, "www-authenticate").some((value) => /(?:^|,)\s*payment(?:\s+|=|$)/i.test(value));
}

function suffixUrl(raw, suffix) {
  const url = new URL(raw);
  url.search = "";
  url.hash = "";
  let path = url.pathname || "/";
  if (path.endsWith("/")) path = path.slice(0, -1);
  if (!path.endsWith(`/${suffix}`)) path = `${path}/${suffix}`;
  url.pathname = path || `/${suffix}`;
  return url;
}

function originPath(raw, path) {
  const url = new URL(raw);
  const next = new URL(url.origin);
  next.pathname = path;
  return next;
}

async function tryRequest(url, options) {
  try {
    const response = await requestPublic(url, options);
    return { response };
  } catch (error) {
    return { error };
  }
}

function rpcBody(id, method) {
  if (method !== "initialize" && method !== "tools/list") throw new Error("refused_method");
  if (method === "initialize") {
    return JSON.stringify({
      jsonrpc: "2.0",
      id,
      method,
      params: {
        protocolVersion: "2025-11-25",
        capabilities: {},
        clientInfo: { name: "neomorphic-conformance-probe", version: "1.0.0" },
      },
    });
  }
  return JSON.stringify({ jsonrpc: "2.0", id, method, params: {} });
}

export async function probeTarget(target, options = {}) {
  const started = Date.now();
  const base = {
    timeoutMs: options.timeoutMs || REQUEST_TIMEOUT_MS,
    maxRedirects: options.maxRedirects ?? MAX_REDIRECTS,
    allowLoopbackForTests: options.allowLoopbackForTests === true,
    lookup: options.lookup,
  };
  try {
    if (target.protocol === "x402") return await probeX402(target, base, started);
    if (target.protocol === "mcp") return await probeMcp(target, base, started);
    if (target.protocol === "mpp") return await probeMpp(target, base, started);
    if (target.protocol === "a2a") return await probeA2a(target, base, started);
    return unreachable(target, "connect_failed", started);
  } catch (error) {
    return unreachable(target, classifyTransport(error), started);
  }
}

async function probeX402(target, base, started) {
  const got = await tryRequest(target.url, { ...base, method: "GET", headers: { Accept: "application/json" } });
  if (!got.response) return unreachable(target, classifyTransport(got.error), started);
  const optionsResponse = await tryRequest(target.url, {
    ...base,
    method: "OPTIONS",
    headers: {
      Accept: "application/json",
      "Access-Control-Request-Method": "GET",
      "Access-Control-Request-Headers": "Content-Type",
    },
  });
  const metrics = paymentFacts(got.response);
  metrics.elapsed_ms = Date.now() - started;
  metrics.options_status = optionsResponse.response ? optionsResponse.response.statusCode : 0;
  const judged = judgeX402(metrics);
  return finish(target, got.response.statusCode, judged, metrics);
}

async function probeMcp(target, base, started) {
  const cardUrl = suffixUrl(target.url, "server-card");
  const catalogUrl = originPath(target.url, "/.well-known/ai-catalog.json");
  const legacyUrl = originPath(target.url, "/.well-known/mcp/server-card.json");
  const acceptCard = { Accept: "application/mcp-server-card+json, application/json" };
  const init = await tryRequest(target.url, {
    ...base,
    method: "POST",
    allowPost: true,
    headers: {
      Accept: "application/json, text/event-stream",
      "Content-Type": "application/json",
      "MCP-Protocol-Version": "2025-11-25",
    },
    body: rpcBody(1, "initialize"),
  });
  if (!init.response) return unreachable(target, classifyTransport(init.error), started);
  const card = await tryRequest(cardUrl, { ...base, method: "GET", headers: acceptCard });
  const catalog = await tryRequest(catalogUrl, { ...base, method: "GET", headers: { Accept: "application/ai-catalog+json, application/json" } });
  const legacy = await tryRequest(legacyUrl, { ...base, method: "GET", headers: acceptCard });
  const metrics = {
    ...(card.response ? cardFacts(card.response) : {
      server_card_status: 0, server_card_media_ok: 0, server_card_schema_ok: 0, server_card_etag: 0, server_card_acao_star: 0, server_card_ok: 0,
    }),
    ...(catalog.response ? catalogFacts(catalog.response) : {
      catalog_status: 0, catalog_media_ok: 0, catalog_entries: -1, catalog_ok: 0,
    }),
    ...(legacy.response ? legacyFacts(legacy.response) : { legacy_status: 0, legacy_media_ok: 0 }),
    ...(init.response ? initializeFacts(init.response) : { initialize_status: 0, initialize_ok: 0, protocol_match: 0, canListTools: false }),
  };
  let tools = { tools_list_status: 0, tools_list_ok: 0, tools: 0, tools_missing_hint: 0, tools_with_hint: 0 };
  if (metrics.canListTools) {
    const listed = await tryRequest(target.url, {
      ...base,
      method: "POST",
      allowPost: true,
      headers: {
        Accept: "application/json, text/event-stream",
        "Content-Type": "application/json",
        "MCP-Protocol-Version": "2025-11-25",
      },
      body: rpcBody(2, "tools/list"),
    });
    if (listed.response) tools = toolFacts(listed.response);
  }
  delete metrics.canListTools;
  Object.assign(metrics, tools);
  const primary = init.response || card.response;
  metrics.header_block_bytes = headerBlockBytes(primary.statusCode, primary.statusMessage, primary.httpVersion, primary.rawHeaders);
  metrics.elapsed_ms = Date.now() - started;
  const judged = judgeMcp(metrics);
  return finish(target, primary.statusCode, judged, metrics);
}

async function probeMpp(target, base, started) {
  const got = await tryRequest(target.url, { ...base, method: "GET", headers: { Accept: "application/json" } });
  if (!got.response) return unreachable(target, classifyTransport(got.error), started);
  const response = got.response;
  const metrics = {
    elapsed_ms: Date.now() - started,
    http_402: response.statusCode === 402 ? 1 : 0,
    www_authenticate: paymentChallenge(response.rawHeaders) ? 1 : 0,
    expose_www_authenticate: hasToken(response.rawHeaders, "access-control-expose-headers", "www-authenticate") ? 1 : 0,
    expose_payment_receipt: hasToken(response.rawHeaders, "access-control-expose-headers", "payment-receipt") ? 1 : 0,
    acao_present: headerValues(response.rawHeaders, "access-control-allow-origin").some((value) => value.trim()) ? 1 : 0,
    header_block_bytes: headerBlockBytes(response.statusCode, response.statusMessage, response.httpVersion, response.rawHeaders),
    redirect_hops: response.redirects || 0,
  };
  const pass = metrics.http_402 === 1
    && metrics.www_authenticate === 1
    && metrics.expose_www_authenticate === 1
    && metrics.expose_payment_receipt === 1
    && metrics.acao_present === 1;
  return finish(target, response.statusCode, { verdict: pass ? "pass" : "fail", failureCodes: [] }, metrics);
}

async function probeA2a(target, base, started) {
  const got = await tryRequest(target.url, { ...base, method: "GET", headers: { Accept: "application/json" } });
  if (!got.response) return unreachable(target, classifyTransport(got.error), started);
  const facts = agentFacts(got.response);
  const metrics = {
    ...facts,
    elapsed_ms: Date.now() - started,
    header_block_bytes: headerBlockBytes(got.response.statusCode, got.response.statusMessage, got.response.httpVersion, got.response.rawHeaders),
    redirect_hops: got.response.redirects || 0,
  };
  const codes = facts.agent_card_ok === 1 ? [] : ["a2a_invalid_or_missing_card"];
  return finish(target, got.response.statusCode, { verdict: facts.agent_card_ok === 1 ? "pass" : "fail", failureCodes: codes }, metrics);
}

function finish(target, statusCode, judged, metrics) {
  const clean = {};
  for (const [key, value] of Object.entries(metrics)) {
    if (typeof value !== "number" || !Number.isInteger(value)) {
      throw new Error(`non_integer_metric ${key}`);
    }
    clean[key] = value;
  }
  return {
    url: target.url,
    protocol: target.protocol,
    statusCode: statusCode || 0,
    verdict: judged.verdict,
    failureCodes: judged.failureCodes,
    outcome: "http",
    metrics: clean,
  };
}

class Semaphore {
  constructor(limit) {
    this.limit = limit;
    this.active = 0;
    this.waiters = [];
  }

  async acquire() {
    if (this.active >= this.limit) {
      await new Promise((resolve) => this.waiters.push(resolve));
    }
    this.active += 1;
  }

  release() {
    this.active -= 1;
    const next = this.waiters.shift();
    if (next) next();
  }
}

export async function probeAll(targets, options = {}) {
  const concurrency = options.concurrency || DEFAULT_CONCURRENCY;
  const gate = new Semaphore(concurrency);
  const tails = new Map();
  const deadline = options.deadlineMs ? Date.now() + options.deadlineMs : 0;
  const results = [];
  let completed = 0;
  const lock = (origin, fn) => {
    const prev = tails.get(origin) || Promise.resolve();
    const run = prev.then(fn, fn);
    tails.set(origin, run.then(() => undefined, () => undefined));
    return run;
  };
  await Promise.all(targets.map((target) => lock(new URL(target.url).origin, async () => {
    if (deadline && Date.now() > deadline && completed >= 1500) {
      results.push({ skipped: true });
      return;
    }
    await gate.acquire();
    try {
      const result = await probeTarget(target, options);
      results.push(result);
      completed += 1;
      if (options.onProgress && completed % 100 === 0) options.onProgress(completed, result);
    } finally {
      gate.release();
    }
  })));
  return {
    results: results.filter((item) => item && !item.skipped),
    notAttempted: results.filter((item) => item && item.skipped).length,
  };
}

export function summarize(results, harvested) {
  const funnel = {
    harvested,
    not_attempted: harvested - results.length,
    attempted: results.length,
    ssrf_blocked: 0,
    dns_unresolved: 0,
    ssrf_allowed: 0,
    connect_failed: 0,
    tls_failed: 0,
    timeout: 0,
    http_responded: 0,
    dns_tls_reachable: 0,
    protocol_checked: 0,
    pass: 0,
    warn: 0,
    fail: 0,
    unreachable: 0,
  };
  const byProtocol = {};
  const byFailure = Object.fromEntries(FAILURE_CODES.map((code) => [code, 0]));
  for (const result of results) {
    if (!byProtocol[result.protocol]) {
      byProtocol[result.protocol] = emptyProtocol();
    }
    const bucket = byProtocol[result.protocol];
    bucket.targets += 1;
    if (result.outcome === "http") {
      funnel.http_responded += 1;
      funnel.protocol_checked += 1;
      funnel[result.verdict] += 1;
      bucket[result.verdict] += 1;
      bucket.http_responded += 1;
      addMetrics(bucket, result);
    } else {
      funnel[result.outcome] += 1;
      funnel.unreachable += 1;
      bucket.unreachable += 1;
    }
    for (const code of result.failureCodes || []) {
      if (!Object.prototype.hasOwnProperty.call(byFailure, code)) throw new Error(`unknown_failure ${code}`);
      byFailure[code] += 1;
    }
  }
  funnel.dns_tls_reachable = funnel.http_responded;
  funnel.ssrf_allowed = funnel.attempted - funnel.ssrf_blocked - funnel.dns_unresolved;
  assertFunnel(funnel);
  return { funnel, byProtocol, byFailure };
}

function emptyProtocol() {
  return {
    targets: 0,
    pass: 0,
    warn: 0,
    fail: 0,
    unreachable: 0,
    http_responded: 0,
    http_402: 0,
    header_pass: 0,
    header_warn: 0,
    header_overflow: 0,
    bazaar_present: 0,
    cors_expose_ok: 0,
    decoded: 0,
    server_card_ok: 0,
    server_card_status_200: 0,
    server_card_media_ok: 0,
    server_card_schema_ok: 0,
    server_card_etag: 0,
    server_card_acao_star: 0,
    catalog_ok: 0,
    catalog_status_200: 0,
    catalog_media_ok: 0,
    legacy_status_200: 0,
    initialize_ok: 0,
    protocol_match: 0,
    tools_list_ok: 0,
    tools: 0,
    tools_missing_hint: 0,
    tools_with_hint: 0,
    www_authenticate: 0,
    expose_www_authenticate: 0,
    expose_payment_receipt: 0,
    agent_card_ok: 0,
  };
}

function addMetrics(bucket, result) {
  const metrics = result.metrics || {};
  const bump = (key, metric) => {
    if (metrics[metric] === 1) bucket[key] += 1;
  };
  bump("http_402", "http_402");
  bump("bazaar_present", "bazaar_present");
  bump("cors_expose_ok", "expose_payment_required");
  if (metrics.encoding === 1 || metrics.encoding === 2) bucket.decoded += 1;
  if (result.protocol === "x402" && metrics.payment_required_present === 1) {
    if (metrics.payment_required_value_bytes > VALUE_OVERFLOW || metrics.header_block_bytes > HEADER_BLOCK_MAX) bucket.header_overflow += 1;
    else if (metrics.payment_required_value_bytes > VALUE_PASS_MAX) bucket.header_warn += 1;
    else bucket.header_pass += 1;
  }
  bump("server_card_ok", "server_card_ok");
  bump("server_card_media_ok", "server_card_media_ok");
  bump("server_card_schema_ok", "server_card_schema_ok");
  bump("server_card_etag", "server_card_etag");
  bump("server_card_acao_star", "server_card_acao_star");
  if (metrics.server_card_status === 200) bucket.server_card_status_200 += 1;
  bump("catalog_ok", "catalog_ok");
  bump("catalog_media_ok", "catalog_media_ok");
  if (metrics.catalog_status === 200) bucket.catalog_status_200 += 1;
  if (metrics.legacy_status === 200) bucket.legacy_status_200 += 1;
  bump("initialize_ok", "initialize_ok");
  bump("protocol_match", "protocol_match");
  bump("tools_list_ok", "tools_list_ok");
  bucket.tools += metrics.tools || 0;
  bucket.tools_missing_hint += metrics.tools_missing_hint || 0;
  bucket.tools_with_hint += metrics.tools_with_hint || 0;
  bump("www_authenticate", "www_authenticate");
  bump("expose_www_authenticate", "expose_www_authenticate");
  bump("expose_payment_receipt", "expose_payment_receipt");
  bump("agent_card_ok", "agent_card_ok");
}

function assertFunnel(funnel) {
  const unreachable = funnel.ssrf_blocked + funnel.dns_unresolved + funnel.connect_failed + funnel.tls_failed + funnel.timeout;
  if (funnel.unreachable !== unreachable) throw new Error("funnel_unreachable");
  if (funnel.pass + funnel.warn + funnel.fail !== funnel.protocol_checked) throw new Error("funnel_verdicts");
  if (funnel.protocol_checked !== funnel.http_responded) throw new Error("funnel_http");
  if (funnel.dns_tls_reachable !== funnel.http_responded) throw new Error("funnel_tls");
  if (funnel.protocol_checked + funnel.unreachable !== funnel.attempted) throw new Error("funnel_attempted");
  if (funnel.ssrf_allowed !== funnel.connect_failed + funnel.tls_failed + funnel.timeout + funnel.http_responded) {
    throw new Error("funnel_allowed");
  }
  if (funnel.harvested !== funnel.attempted + funnel.not_attempted) throw new Error("funnel_harvested");
}
