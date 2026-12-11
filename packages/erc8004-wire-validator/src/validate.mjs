// SPDX-License-Identifier: MIT
// Read-only ERC-8004 wire validator. responseHash is keccak256 of the receipt bytes
// and is never placed inside those bytes.

import http from "node:http";
import https from "node:https";
import { encodeValidationResponse } from "./abi-encode.mjs";
import { canonicalJson, hashTarget } from "./anonymize.mjs";
import { keccak256 } from "./keccak256.mjs";
import { REGISTRATION_TYPE, emptyProtocols, scoreObservations } from "./score.mjs";
import { LookupError, SsrfError, assertPublicUrl } from "./ssrf.mjs";

export const USER_AGENT = "erc8004-wire-validator/0.1.0 (contact@neomorphic.io)";
export const RECEIPT_SCHEMA = "neomorphic.erc8004.wire-validation.v1";
export const REQUEST_SCHEMA = "neomorphic.erc8004.wire-request.v1";
const TAG = "wire-conformance-v1";

export class ProbeError extends Error {
  constructor(code) {
    super(code);
    this.name = "ProbeError";
    this.code = code;
  }
}

const TLS_CODES = new Set([
  "UNABLE_TO_VERIFY_LEAF_SIGNATURE",
  "CERT_HAS_EXPIRED",
  "ERR_TLS_CERT_ALTNAME_INVALID",
  "DEPTH_ZERO_SELF_SIGNED_CERT",
  "EPROTO",
  "ERR_SSL_DECRYPTION_FAILED_OR_BAD_RECORD_MAC",
  "CERT_ALTNAME_INVALID",
]);

export function classifyNetError(error) {
  if (error instanceof SsrfError) return "ssrf_blocked";
  if (error instanceof LookupError) return "dns_unresolved";
  const code = error && (error.code || error.message);
  if (code === "timeout" || code === "ETIMEDOUT" || code === "UND_ERR_CONNECT_TIMEOUT") return "timeout";
  if (code === "ENOTFOUND" || code === "EAI_AGAIN" || code === "EAI_NODATA" || code === "dns_failed" || code === "dns_empty") {
    return "dns_unresolved";
  }
  if (TLS_CODES.has(code)) return "tls_failed";
  return "connect_failed";
}

function headerValue(headers, name) {
  const value = headers[String(name).toLowerCase()];
  if (Array.isArray(value)) return value.join(", ");
  return value == null ? "" : String(value);
}

function headerTokens(value) {
  return String(value || "").split(",").map((item) => item.trim().toLowerCase()).filter(Boolean);
}

function parseJson(body) {
  const text = body.toString("utf8").replace(/^\uFEFF/, "").trim();
  if (!text || (text[0] !== "{" && text[0] !== "[")) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function decodePayment(value) {
  if (!value) return null;
  const text = String(value).trim();
  if (text.startsWith("{") || text.startsWith("[")) return parseJson(Buffer.from(text));
  try {
    const decoded = Buffer.from(text, "base64").toString("utf8");
    if (decoded.trim().startsWith("{")) return parseJson(Buffer.from(decoded));
  } catch {
    return null;
  }
  return null;
}

function hasBazaar(value) {
  return Boolean(value && typeof value === "object" && (
    (value.extensions && typeof value.extensions.bazaar === "object" && value.extensions.bazaar)
    || (value.bazaar && typeof value.bazaar === "object")
  ));
}

function rpcMessages(body, contentType) {
  const text = body.toString("utf8");
  if (String(contentType).includes("text/event-stream")) {
    const messages = [];
    for (const line of text.split(/\r?\n/)) {
      if (!line.startsWith("data:")) continue;
      const payload = line.slice(5).trim();
      if (!payload || payload === "[DONE]") continue;
      try {
        messages.push(JSON.parse(payload));
      } catch {
        // Ignore a non-JSON event line.
      }
    }
    return messages;
  }
  const parsed = parseJson(body);
  return parsed ? [parsed] : [];
}

function isRegistration(doc) {
  return Boolean(doc && typeof doc === "object" && !Array.isArray(doc) && doc.type === REGISTRATION_TYPE);
}

function isServerCard(doc) {
  return Boolean(doc && typeof doc === "object" && !Array.isArray(doc) && typeof doc.name === "string");
}

export async function pinnedRequest(input, options = {}) {
  const method = String(options.method || "GET").toUpperCase();
  const mcp = options.mcp === true;
  if (!["GET", "HEAD", "OPTIONS"].includes(method) && !(method === "POST" && mcp)) {
    throw new ProbeError("method_forbidden");
  }
  const { url, addresses } = await assertPublicUrl(input, {
    allowLoopbackForTests: options.allowLoopbackForTests === true,
    lookup: options.lookup,
  });
  let last = null;
  for (const address of addresses.slice(0, 2)) {
    try {
      return await once(url, address, { ...options, method });
    } catch (error) {
      last = error;
      if (classifyNetError(error) === "timeout") throw new ProbeError("timeout");
    }
  }
  const code = classifyNetError(last);
  throw new ProbeError(code);
}

function once(url, address, options) {
  const lib = url.protocol === "https:" ? https : http;
  const body = options.body == null ? null : Buffer.from(options.body);
  const headers = {
    host: url.host,
    accept: options.accept || "application/json, */*;q=0.1",
    "accept-encoding": "identity",
    connection: "close",
    "user-agent": USER_AGENT,
    ...(options.headers || {}),
    "x-pilot-qa": "1",
  };
  if (body) {
    headers["content-type"] = options.contentType || "application/json";
    headers["content-length"] = String(body.length);
  }
  const family = Number(address.family) === 6 ? 6 : 4;
  const timeoutMs = options.timeoutMs ?? 4000;
  const maxBytes = options.maxBytes ?? 131072;
  return new Promise((resolve, reject) => {
    const req = lib.request({
      hostname: url.hostname,
      servername: url.hostname,
      port: url.port || (url.protocol === "https:" ? 443 : 80),
      path: `${url.pathname}${url.search}`,
      method: options.method,
      headers,
      timeout: timeoutMs,
      lookup(_hostname, opts, callback) {
        if (typeof opts === "function") {
          opts(null, address.address, family);
          return;
        }
        const done = callback;
        if (opts && opts.all) done(null, [{ address: address.address, family }]);
        else done(null, address.address, family);
      },
    }, (res) => {
      const chunks = [];
      let size = 0;
      res.on("data", (chunk) => {
        if (size < maxBytes) chunks.push(chunk.subarray(0, Math.max(0, maxBytes - size)));
        size += chunk.length;
      });
      res.on("end", () => {
        resolve({
          status: res.statusCode || 0,
          headers: res.headers,
          body: Buffer.concat(chunks),
        });
      });
      res.on("error", () => reject(new ProbeError("connect_failed")));
    });
    req.on("timeout", () => {
      req.destroy();
      reject(new ProbeError("timeout"));
    });
    req.on("error", (error) => reject(new ProbeError(classifyNetError(error))));
    if (body) req.write(body);
    req.end();
  });
}

async function getJson(url, options) {
  const response = await pinnedRequest(url, { ...options, method: "GET" });
  return {
    ...response,
    json: parseJson(response.body),
    redirected: response.status >= 300 && response.status < 400,
  };
}

function originOf(target) {
  const url = new URL(target);
  return url.origin;
}

function sameOrigin(target, base) {
  try {
    return new URL(target).origin === new URL(base).origin;
  } catch {
    return false;
  }
}

function serviceList(registration, base) {
  if (!registration || !Array.isArray(registration.services)) return [];
  const out = [];
  for (const service of registration.services) {
    if (!service || typeof service.endpoint !== "string") continue;
    let absolute;
    try {
      absolute = new URL(service.endpoint, base).href;
    } catch {
      continue;
    }
    out.push({ name: String(service.name || ""), url: absolute });
  }
  return out;
}

function pickService(services, pattern) {
  return services.find((service) => pattern.test(service.name) || pattern.test(service.url)) || null;
}

function readX402(response) {
  const raw = headerValue(response.headers, "payment-required");
  const decoded = decodePayment(raw);
  const expose = headerTokens(headerValue(response.headers, "access-control-expose-headers"));
  return {
    paymentRequiredBytes: raw ? Buffer.byteLength(raw) : null,
    bazaar: hasBazaar(decoded) || (response.status === 402 && hasBazaar(response.json)),
    allowOrigin: headerValue(response.headers, "access-control-allow-origin").trim().length > 0,
    exposePayment: expose.includes("payment-required"),
  };
}

function readMpp(response) {
  const www = headerValue(response.headers, "www-authenticate");
  const expose = headerTokens(headerValue(response.headers, "access-control-expose-headers"));
  const code = response.json && (response.json.code || response.json.error);
  return {
    paymentScheme: response.status === 402 && /(^|,\s*)payment(\s|=|$)/i.test(www),
    receiptRequired: response.status === 401 && String(code || "") === "receipt_required",
    exposeAuthenticate: expose.includes("www-authenticate"),
  };
}

async function readMcp(url, options) {
  const initBody = JSON.stringify({
    jsonrpc: "2.0",
    id: 1,
    method: "initialize",
    params: {
      protocolVersion: "2025-06-18",
      capabilities: {},
      clientInfo: { name: "erc8004-wire-validator", version: "0.1.0" },
    },
  });
  const init = await pinnedRequest(url, {
    ...options,
    method: "POST",
    mcp: true,
    body: initBody,
    accept: "application/json, text/event-stream",
  });
  const session = headerValue(init.headers, "mcp-session-id");
  const revision = headerValue(init.headers, "mcp-protocol-version");
  const headers = {};
  if (session) headers["mcp-session-id"] = session;
  if (revision) headers["mcp-protocol-version"] = revision;
  const listBody = JSON.stringify({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} });
  const list = await pinnedRequest(url, {
    ...options,
    method: "POST",
    mcp: true,
    body: listBody,
    headers,
    accept: "application/json, text/event-stream",
  });
  const messages = rpcMessages(list.body, headerValue(list.headers, "content-type"));
  const found = messages.find((message) => message && message.result && Array.isArray(message.result.tools));
  return found ? found.result.tools : [];
}

function buildBundle(scored, targetHash, responseUri, registry) {
  const receipt = {
    schema: RECEIPT_SCHEMA,
    tag: TAG,
    score: scored.score,
    target_hash: targetHash,
    checks: scored.checks,
    failure_codes: scored.failure_codes,
    protocols: scored.protocols,
  };
  const receiptBytes = canonicalJson(receipt);
  if (receiptBytes.includes("responseHash")) throw new Error("response_hash_in_body");
  const responseHash = keccak256(receiptBytes);
  const requestHash = keccak256(canonicalJson({ schema: REQUEST_SCHEMA, target_hash: targetHash }));
  let calldata = { broadcast: false, unsigned: true, to: null, data: null, selector: null };
  if (typeof responseUri === "string" && responseUri.startsWith("https://")) {
    calldata = encodeValidationResponse({
      requestHash,
      response: scored.score,
      responseURI: responseUri,
      responseHash,
      tag: TAG,
      registry: registry || null,
    });
  }
  return { receiptBytes, receiptJson: receipt, responseHash, calldata };
}

export async function validateWire(targetUrl, options = {}) {
  const baseOptions = {
    allowLoopbackForTests: options.allowLoopbackForTests === true,
    lookup: options.lookup,
    timeoutMs: options.timeoutMs ?? (options.profile === "benchmark" ? 1500 : 4000),
  };
  const primary = await getJson(targetUrl, baseOptions);
  if (primary.redirected) {
    const scored = scoreObservations({
      registration: null,
      catalog: null,
      serverCard: null,
      tools: null,
      x402: null,
      mpp: null,
      a2a: null,
      allowLoopback: baseOptions.allowLoopbackForTests,
      redirectRejected: true,
    });
    const responseUri = options.responseUri || (String(targetUrl).startsWith("https://") ? targetUrl : null);
    return buildBundle(scored, hashTarget(targetUrl), responseUri, options.registry);
  }
  const origin = originOf(targetUrl);
  let registration = isRegistration(primary.json) ? primary.json : null;
  if (!registration) {
    try {
      const alt = await getJson(new URL("/.well-known/agent-registration.json", origin).href, baseOptions);
      if (!alt.redirected && alt.status === 200 && isRegistration(alt.json)) registration = alt.json;
    } catch {
      registration = null;
    }
  }
  let catalog = null;
  try {
    const response = await getJson(new URL("/.well-known/ai-catalog.json", origin).href, baseOptions);
    if (!response.redirected && response.status === 200 && response.json && typeof response.json === "object" && !Array.isArray(response.json)) {
      catalog = response.json;
    }
  } catch {
    catalog = null;
  }
  let serverCard = null;
  for (const path of ["/mcp/server-card", "/.well-known/mcp/server-card.json"]) {
    if (serverCard) break;
    try {
      const response = await getJson(new URL(path, origin).href, baseOptions);
      if (!response.redirected && isServerCard(response.json) && response.status === 200) serverCard = response.json;
    } catch {
      serverCard = serverCard;
    }
  }
  const services = serviceList(registration, origin);
  const mcpService = pickService(services, /mcp/i);
  let tools = null;
  if (mcpService && (sameOrigin(mcpService.url, origin) || mcpService.url.startsWith("https://") || baseOptions.allowLoopbackForTests)) {
    try {
      tools = await readMcp(mcpService.url, baseOptions);
    } catch {
      tools = null;
    }
  }
  const x402Service = pickService(services, /x402|payment/i);
  let x402 = null;
  if (x402Service) {
    try {
      const response = await getJson(x402Service.url, baseOptions);
      if (!response.redirected) x402 = readX402(response);
    } catch {
      x402 = null;
    }
  }
  const mppService = pickService(services, /mpp/i);
  let mpp = null;
  if (mppService) {
    try {
      const response = await getJson(mppService.url, baseOptions);
      if (!response.redirected) mpp = readMpp(response);
    } catch {
      mpp = null;
    }
  }
  let a2a = null;
  const a2aService = pickService(services, /a2a|agent-card/i);
  const a2aUrl = a2aService ? a2aService.url : new URL("/.well-known/agent-card.json", origin).href;
  try {
    const response = await getJson(a2aUrl, baseOptions);
    if (!response.redirected && response.status === 200 && response.json && typeof response.json === "object") {
      a2a = response.json;
    }
  } catch {
    a2a = null;
  }
  if (!a2a && a2aService) {
    try {
      const response = await getJson(new URL("/.well-known/agent-card.json", origin).href, baseOptions);
      if (!response.redirected && response.status === 200 && response.json && typeof response.json === "object") {
        a2a = response.json;
      }
    } catch {
      a2a = null;
    }
  }
  if (options.profile !== "benchmark") {
    const registrationUrl = isRegistration(primary.json)
      ? targetUrl
      : new URL("/.well-known/agent-registration.json", origin).href;
    try {
      await pinnedRequest(registrationUrl, { ...baseOptions, method: "HEAD" });
    } catch {
      // HEAD is observed and does not change the score.
    }
    if (x402Service) {
      try {
        await pinnedRequest(x402Service.url, { ...baseOptions, method: "OPTIONS" });
      } catch {
        // OPTIONS is observed and does not change the score.
      }
    }
  }
  const scored = scoreObservations({
    registration,
    catalog,
    serverCard,
    tools,
    x402,
    mpp,
    a2a,
    allowLoopback: baseOptions.allowLoopbackForTests,
    redirectRejected: false,
  });
  const responseUri = options.responseUri || (String(targetUrl).startsWith("https://") ? targetUrl : null);
  return buildBundle(scored, hashTarget(targetUrl), responseUri, options.registry);
}

export function zeroScore() {
  return {
    score: 0,
    earned: new Array(18).fill(0),
    failure_codes: [],
    protocols: emptyProtocols(),
  };
}
