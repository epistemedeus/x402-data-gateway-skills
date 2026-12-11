// SPDX-License-Identifier: MIT
// SSRF-guarded, DNS-pinned read-only probe. GET, HEAD, and OPTIONS, plus
// MCP initialize and tools/list. No tool call and no payment.

import http from "node:http";
import https from "node:https";
import { brotliDecompressSync, gunzipSync, inflateSync } from "node:zlib";
import { catalogClass, isCardShaped, readServerCard } from "./catalog-reader.mjs";
import { LookupError, SsrfError, assertPublicUrl, cachedLookup, defaultLookup, nextUrl } from "./ssrf.mjs";

export const PROBE_USER_AGENT = "neomorphic-mcp-registry-pulse/0.1 (contact@neomorphic.io)";
export const QA_HEADER_NAME = "X-Pilot-QA";
export const QA_HEADER_VALUE = "1";
export const PULSE_METHODS = ["GET", "HEAD", "OPTIONS", "initialize", "tools/list"];
export const REQUEST_TIMEOUT_MS = 2200;
export const MAX_BODY_BYTES = 131072;
export const MAX_REDIRECTS = 2;
const RPC_METHODS = new Set(["initialize", "tools/list"]);

export function probeHeaders(extra = {}) {
  return {
    ...extra,
    "User-Agent": PROBE_USER_AGENT,
    [QA_HEADER_NAME]: QA_HEADER_VALUE,
    "Accept-Encoding": "identity",
    Connection: "close",
  };
}

function headerValue(rawHeaders, name) {
  const want = name.toLowerCase();
  for (let i = 0; i < rawHeaders.length; i += 2) {
    if (String(rawHeaders[i]).toLowerCase() === want) return String(rawHeaders[i + 1]);
  }
  return "";
}

function decodeBody(buffer, rawHeaders) {
  const encoding = headerValue(rawHeaders, "content-encoding").toLowerCase();
  try {
    if (encoding.includes("gzip")) return gunzipSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
    if (encoding.includes("br")) return brotliDecompressSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
    if (encoding.includes("deflate")) return inflateSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
  } catch {
    return buffer;
  }
  return buffer;
}

export function parsePayload(buffer, rawHeaders = []) {
  const text = decodeBody(buffer, rawHeaders).toString("utf8");
  const type = headerValue(rawHeaders, "content-type").split(";", 1)[0].trim().toLowerCase();
  if (type === "text/event-stream" || text.includes("\ndata:") || text.startsWith("data:")) {
    for (const line of text.split(/\r?\n/)) {
      if (!line.startsWith("data:")) continue;
      const part = line.slice(5).trim();
      if (!part || part === "[DONE]") continue;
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
    let settled = false;
    const finish = (error, buf) => {
      if (settled) return;
      settled = true;
      if (error) reject(error);
      else resolve(buf);
    };
    res.on("data", (chunk) => {
      size += chunk.length;
      if (size > max) {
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

function assertRpcBody(body) {
  let parsed;
  try {
    parsed = JSON.parse(body);
  } catch {
    throw new Error("refused_post");
  }
  if (!parsed || typeof parsed.method !== "string" || !RPC_METHODS.has(parsed.method)) {
    throw new Error("refused_post");
  }
}

function rawRequest(checked, options) {
  const method = options.method || "GET";
  if (!["GET", "HEAD", "OPTIONS", "POST"].includes(method)) {
    return Promise.reject(new Error("refused_method"));
  }
  if (method === "POST") {
    if (options.allowPost !== true) return Promise.reject(new Error("refused_post"));
    assertRpcBody(options.body || "");
  }
  const url = checked.url;
  const address = checked.addresses[0];
  const lib = url.protocol === "http:" ? http : https;
  const headers = probeHeaders(options.headers || {});
  headers.Host = url.host;
  if (options.body) headers["Content-Length"] = String(Buffer.byteLength(options.body));
  const hostName = url.hostname.replace(/^\[|\]$/g, "");
  const literal = checked.addresses.some((item) => item.address === hostName);
  const timeoutMs = options.timeoutMs || REQUEST_TIMEOUT_MS;
  return new Promise((resolve, reject) => {
    const req = lib.request({
      agent: false,
      protocol: url.protocol,
      host: address.address,
      family: address.family,
      servername: url.protocol === "https:" && !literal ? url.hostname : undefined,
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
        (buffer) => {
          clearTimeout(timer);
          const rawHeaders = res.rawHeaders || [];
          resolve({
            statusCode: res.statusCode || 0,
            rawHeaders,
            body: decodeBody(buffer, rawHeaders),
          });
        },
        fail,
      );
    });
    if (options.body) req.write(options.body);
    req.end();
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
    const location = headerValue(response.rawHeaders, "location");
    const redirect = [301, 302, 303, 307, 308].includes(response.statusCode);
    const canFollow = method === "GET" || method === "HEAD" || response.statusCode === 307 || response.statusCode === 308;
    if (!redirect || !location || hops >= maxRedirects || !canFollow) {
      return { ...response, redirects: hops, finalUrl: current };
    }
    const next = nextUrl(current, location);
    hops += 1;
    if (response.statusCode === 303 || ((response.statusCode === 301 || response.statusCode === 302) && method === "HEAD")) {
      method = "GET";
      body = undefined;
    }
    current = next;
  }
}

export function classifyTransport(error) {
  if (error instanceof SsrfError) return "ssrf_blocked";
  const code = String(error && error.code ? error.code : "");
  const message = String(error && error.message ? error.message : "");
  if (code === "ETIMEOUT" || code === "ETIMEDOUT" || /timeout/i.test(message)) return "timeout";
  if (error instanceof LookupError || code === "ENOTFOUND" || code === "EAI_AGAIN" || code === "ENODATA") {
    return "dns_unresolved";
  }
  if (/CERT_|ERR_TLS_|ERR_SSL_|UNABLE_TO_VERIFY|ERR_OSSL_|EPROTO/.test(code) || /certificate|tls|ssl/i.test(message)) {
    return "tls_failed";
  }
  return "connect_failed";
}

function legacyCardUrl(remote) {
  const url = new URL(remote);
  url.search = "";
  url.hash = "";
  const path = url.pathname.endsWith("/") ? url.pathname.slice(0, -1) : url.pathname;
  url.pathname = `${path}/server-card`;
  return url;
}

function originUrl(origin, path) {
  return new URL(path, origin.endsWith("/") ? origin : `${origin}/`);
}

function emptySignals() {
  return {
    catalog: "absent",
    canonical_200: 0,
    legacy_200: 0,
    server_card_spec_version: 0,
    initialize_ok: 0,
    tools_list_ok: 0,
    all_readonly_hint: 0,
    agent_card_200: 0,
    registration_200: 0,
    failures: [],
  };
}

function pickOutcome(failures) {
  const order = ["ssrf_blocked", "dns_unresolved", "tls_failed", "timeout", "connect_failed"];
  for (const code of order) {
    if (failures.includes(code)) return code;
  }
  return "connect_failed";
}

async function safeRequest(url, options) {
  try {
    const response = await requestPublic(url, options);
    return { status: response.statusCode || 0, response, failure: "" };
  } catch (error) {
    return { status: 0, response: null, failure: classifyTransport(error) };
  }
}

function jsonObject(response) {
  if (!response || response.statusCode !== 200) return null;
  const parsed = parsePayload(response.body, response.rawHeaders);
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
  return parsed;
}

function rpcResult(payload) {
  if (!payload || payload.error || !payload.result || typeof payload.result !== "object") return null;
  return payload.result;
}

function sessionHeader(rawHeaders) {
  const value = headerValue(rawHeaders, "mcp-session-id").trim();
  if (!value || /[\r\n]/.test(value) || value.length > 200) return "";
  return value;
}

function protocolHeader(result) {
  const value = result && typeof result.protocolVersion === "string" ? result.protocolVersion : "";
  return /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value) ? value : "";
}

function readonlyComplete(result) {
  if (!result || !Array.isArray(result.tools) || result.nextCursor) return 0;
  return result.tools.every((tool) => tool && tool.annotations && typeof tool.annotations.readOnlyHint === "boolean") ? 1 : 0;
}

function rpcBody(id, method, params) {
  return JSON.stringify({ jsonrpc: "2.0", id, method, params });
}

export async function probeHost(remoteUrl, options = {}) {
  const signals = emptySignals();
  let remote;
  try {
    remote = new URL(remoteUrl);
  } catch {
    signals.failures.push("ssrf_blocked");
    return { outcome: "ssrf_blocked", ...signals };
  }
  const shared = sharedProbeOptions(options);
  const jobs = [
    ["legacy", legacyCardUrl(remote)],
    ["canonical", originUrl(remote.origin, "/.well-known/mcp/server-card.json")],
    ["catalog", originUrl(remote.origin, "/.well-known/ai-catalog.json")],
    ["agent", originUrl(remote.origin, "/.well-known/agent-card.json")],
    ["registration", originUrl(remote.origin, "/.well-known/agent-registration.json")],
    ["head", originUrl(remote.origin, "/.well-known/mcp/server-card.json")],
    ["options", remote],
  ];
  const requests = await Promise.all(jobs.map(async ([name, url]) => {
    const method = name === "head" ? "HEAD" : name === "options" ? "OPTIONS" : "GET";
    const result = await safeRequest(url, { ...shared, method });
    return { name, ...result };
  }));
  const init = await safeRequest(remote, {
    ...shared,
    method: "POST",
    allowPost: true,
    body: rpcBody(1, "initialize", {
      protocolVersion: "2025-06-18",
      capabilities: {},
      clientInfo: { name: "mcp-registry-pulse", version: "0.1.0" },
    }),
    headers: {
      Accept: "application/json, text/event-stream",
      "Content-Type": "application/json",
    },
  });
  requests.push({ name: "initialize", ...init });
  let tools = { status: 0, response: null, failure: init.failure || "connect_failed" };
  if (init.response) {
    const initPayload = parsePayload(init.response.body, init.response.rawHeaders);
    const initResult = rpcResult(initPayload);
    if (initResult) signals.initialize_ok = 1;
    const headers = {
      Accept: "application/json, text/event-stream",
      "Content-Type": "application/json",
    };
    const session = sessionHeader(init.response.rawHeaders);
    if (session) headers["Mcp-Session-Id"] = session;
    const protocol = protocolHeader(initResult);
    if (protocol) headers["MCP-Protocol-Version"] = protocol;
    tools = await safeRequest(remote, {
      ...shared,
      method: "POST",
      allowPost: true,
      body: rpcBody(2, "tools/list", {}),
      headers,
    });
  }
  requests.push({ name: "tools", ...tools });

  const sawHttp = requests.some((item) => item.status > 0);
  for (const item of requests) {
    if (item.failure) signals.failures.push(item.failure);
  }
  const legacy = requests.find((item) => item.name === "legacy");
  const canonical = requests.find((item) => item.name === "canonical");
  const catalog = requests.find((item) => item.name === "catalog");
  const agent = requests.find((item) => item.name === "agent");
  const registration = requests.find((item) => item.name === "registration");
  const legacyBody = jsonObject(legacy && legacy.response);
  const canonicalBody = jsonObject(canonical && canonical.response);
  if (legacyBody && isCardShaped(legacyBody)) {
    signals.legacy_200 = 1;
    if (readServerCard(legacyBody).hasSpecVersion) signals.server_card_spec_version += 1;
  }
  if (canonicalBody && isCardShaped(canonicalBody)) {
    signals.canonical_200 = 1;
    if (readServerCard(canonicalBody).hasSpecVersion) signals.server_card_spec_version += 1;
  }
  const catalogBody = jsonObject(catalog && catalog.response);
  signals.catalog = catalogClass(catalogBody);
  const agentBody = jsonObject(agent && agent.response);
  if (agentBody) signals.agent_card_200 = 1;
  const registrationBody = jsonObject(registration && registration.response);
  if (registrationBody) signals.registration_200 = 1;
  const toolsBody = jsonObject(tools.response);
  const toolsResult = rpcResult(toolsBody);
  if (toolsResult && Array.isArray(toolsResult.tools)) {
    signals.tools_list_ok = 1;
    signals.all_readonly_hint = readonlyComplete(toolsResult);
  }
  const outcome = sawHttp ? "checked" : pickOutcome(signals.failures);
  return { outcome, ...signals };
}

function sharedProbeOptions(options) {
  const timeoutMs = options.timeoutMs || REQUEST_TIMEOUT_MS;
  const lookup = cachedLookup(options.lookup || defaultLookup);
  const timedLookup = (hostname) => {
    let timer;
    const timeout = new Promise((_, reject) => {
      timer = setTimeout(() => {
        const error = new Error("timeout");
        error.code = "ETIMEOUT";
        reject(error);
      }, options.dnsTimeoutMs || 1200);
    });
    return Promise.race([lookup(hostname), timeout]).finally(() => clearTimeout(timer));
  };
  return {
    allowLoopbackForTests: options.allowLoopbackForTests === true,
    lookup: options.lookup ? lookup : timedLookup,
    timeoutMs,
    maxRedirects: options.maxRedirects ?? MAX_REDIRECTS,
  };
}

export async function probeDocument(targetUrl, options = {}) {
  let parsed;
  try {
    parsed = new URL(targetUrl);
  } catch {
    return { outcome: "ssrf_blocked", json_200: 0 };
  }
  const result = await safeRequest(parsed, { ...sharedProbeOptions(options), method: "GET" });
  if (!result.response) return { outcome: result.failure || "connect_failed", json_200: 0 };
  return { outcome: "checked", json_200: jsonObject(result.response) ? 1 : 0 };
}

export function blankHost(hash, collapsed) {
  return {
    host_hash: hash,
    collapsed,
    outcome: "not_attempted",
    catalog: "absent",
    canonical_200: 0,
    legacy_200: 0,
    server_card_spec_version: 0,
    initialize_ok: 0,
    tools_list_ok: 0,
    all_readonly_hint: 0,
    agent_card_200: 0,
    registration_200: 0,
  };
}

export function hostRecord(hash, collapsed, probed) {
  if (!probed) return blankHost(hash, collapsed);
  return {
    host_hash: hash,
    collapsed,
    outcome: probed.outcome,
    catalog: probed.catalog,
    canonical_200: probed.canonical_200,
    legacy_200: probed.legacy_200,
    server_card_spec_version: probed.server_card_spec_version,
    initialize_ok: probed.initialize_ok,
    tools_list_ok: probed.tools_list_ok,
    all_readonly_hint: probed.all_readonly_hint,
    agent_card_200: probed.agent_card_200,
    registration_200: probed.registration_200,
  };
}
