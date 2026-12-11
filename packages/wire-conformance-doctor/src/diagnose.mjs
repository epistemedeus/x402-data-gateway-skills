// SPDX-License-Identifier: MIT
// Orchestrates selected wire checks and an out-of-body Keccak-256 receipt.

import http from "node:http";
import https from "node:https";
import { createHash } from "node:crypto";
import { brotliDecompressSync, gunzipSync, inflateSync } from "node:zlib";
import { keccak256Hex } from "./keccak256.mjs";
import { LookupError, SsrfError, assertPublicUrl, cachedLookup, nextUrl } from "./ssrf.mjs";
import { checkA2a } from "./checks/a2a.mjs";
import { checkErc8004 } from "./checks/erc8004.mjs";
import { checkMcp } from "./checks/mcp.mjs";
import { checkMpp } from "./checks/mpp.mjs";
import { HEADER_BLOCK_MAX, VALUE_PASS_MAX, checkX402 } from "./checks/x402.mjs";

export const USER_AGENT = "wire-conformance-doctor/1.0 (contact@neomorphic.io)";
export const MAX_BODY_BYTES = 262144;
export const PROTOCOLS = ["a2a", "erc8004", "mcp", "mpp", "x402"];
export const WARN_CODES = new Set(["x402_header_over_6500"]);
export const FAILURE_CODES = [
  "a2a_invalid_or_missing_card",
  "cors_missing_payment_required",
  "erc8004_fabricated_zero_hash",
  "erc8004_invalid_registration",
  "erc8004_response_hash_mismatch",
  "mcp_initialize_failed",
  "mcp_missing_readonly_hint",
  "mcp_tools_list_failed",
  "mpp_missing_openapi_offers",
  "mpp_missing_payment_expose",
  "sep2127_missing_ai_catalog",
  "sep2127_missing_canonical_server_card",
  "ssrf_blocked",
  "x402_header_over_6500",
  "x402_header_overflow_8192",
  "x402_invalid_payment_required",
  "x402_missing_bazaar_extension",
  "x402_not_402",
];

const RUNNERS = {
  a2a: checkA2a,
  erc8004: checkErc8004,
  mcp: checkMcp,
  mpp: checkMpp,
  x402: checkX402,
};

const STRIP = new Set(["authorization", "cookie", "proxy-authorization", "set-cookie"]);

export function parseProtocols(value) {
  if (value == null || value === "" || value === "all") return [...PROTOCOLS];
  const list = Array.isArray(value) ? value : String(value).split(",");
  const out = [];
  for (const item of list) {
    const name = String(item).trim().toLowerCase();
    if (!name) continue;
    if (!PROTOCOLS.includes(name)) throw new Error(`unknown_protocol:${name}`);
    if (!out.includes(name)) out.push(name);
  }
  if (out.length === 0) throw new Error("no_protocols");
  return out.sort();
}

export function headerValues(res, name) {
  const want = name.toLowerCase();
  const values = [];
  const raw = res && res.rawHeaders ? res.rawHeaders : [];
  for (let i = 0; i < raw.length; i += 2) {
    if (String(raw[i]).toLowerCase() === want) values.push(String(raw[i + 1]));
  }
  return values;
}

export function hasToken(res, name, token) {
  const want = token.toLowerCase();
  for (const value of headerValues(res, name)) {
    for (const part of value.split(",")) {
      if (part.trim().toLowerCase() === want) return true;
    }
  }
  return false;
}

export function contentType(res) {
  return headerValues(res, "content-type")[0] || "";
}

export function mediaType(res) {
  return contentType(res).split(";", 1)[0].trim().toLowerCase();
}

export function headerBlockBytes(res) {
  const version = res.httpVersion || "1.1";
  let total = Buffer.byteLength(`HTTP/${version} ${res.statusCode} ${res.statusMessage || ""}\r\n`);
  const raw = res.rawHeaders || [];
  for (let i = 0; i < raw.length; i += 2) {
    total += Buffer.byteLength(`${raw[i]}: ${raw[i + 1]}\r\n`);
  }
  return total + 2;
}

function decodeBody(buffer, res) {
  const encoding = (headerValues(res, "content-encoding")[0] || "").toLowerCase();
  try {
    if (encoding.includes("gzip")) return gunzipSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
    if (encoding.includes("br")) return brotliDecompressSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
    if (encoding.includes("deflate")) return inflateSync(buffer, { maxOutputLength: MAX_BODY_BYTES });
  } catch {
    return buffer;
  }
  return buffer;
}

export function parseJson(res) {
  if (!res || !res.ok) return null;
  const text = decodeBody(res.body || Buffer.alloc(0), res).toString("utf8").replace(/^\uFEFF/, "").trim();
  const type = mediaType(res);
  if (type === "text/event-stream" || text.startsWith("data:") || text.includes("\ndata:")) {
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

export function sha256Hex(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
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

function classifyTransport(error) {
  const code = String(error?.code || "");
  const message = String(error?.message || "");
  if (code === "ETIMEOUT" || /timeout/i.test(message)) return "timeout";
  if (/CERT|TLS|SSL|ERR_SSL|EPROTO/.test(code) || /certificate|tls|ssl/i.test(message)) return "tls_failed";
  return "connect_failed";
}

function rawRequest(checked, options) {
  const method = options.method || "GET";
  const url = checked.url;
  const address = checked.addresses[0];
  const lib = url.protocol === "http:" ? http : https;
  const headers = { Connection: "close", "Accept-Encoding": "identity", "User-Agent": USER_AGENT };
  for (const [key, value] of Object.entries(options.headers || {})) {
    if (STRIP.has(key.toLowerCase())) continue;
    if (value != null) headers[key] = String(value);
  }
  headers.Host = url.host;
  const payload = options.body == null ? null : Buffer.from(options.body);
  if (payload) headers["Content-Length"] = String(payload.length);
  const timeoutMs = options.timeoutMs || 8000;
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
      readBody(res, MAX_BODY_BYTES).then(
        (buffer) => {
          clearTimeout(timer);
          resolve({
            statusCode: res.statusCode || 0,
            statusMessage: res.statusMessage || "",
            httpVersion: res.httpVersion || "1.1",
            rawHeaders: res.rawHeaders || [],
            body: buffer,
          });
        },
        fail,
      );
    });
    req.end(payload || undefined);
  });
}

export async function publicRequest(input, options = {}) {
  let method = options.method || "GET";
  if (!["GET", "HEAD", "OPTIONS", "POST"].includes(method)) return { ok: false, code: "refused_method" };
  if (method === "POST" && options.allowPost !== true) return { ok: false, code: "refused_post" };
  let current;
  try {
    current = input instanceof URL ? new URL(input.href) : new URL(String(input));
  } catch {
    return { ok: false, code: "ssrf_blocked", reason: "invalid_url" };
  }
  let body = options.body;
  const maxRedirects = options.maxRedirects ?? 2;
  let hops = 0;
  while (true) {
    let checked;
    try {
      checked = await assertPublicUrl(current, {
        allowLoopback: options.allowLoopback === true,
        lookup: options.lookup,
      });
    } catch (error) {
      if (error instanceof LookupError) return { ok: false, code: "dns_unresolved", reason: error.code };
      if (error instanceof SsrfError) return { ok: false, code: "ssrf_blocked", reason: error.code };
      return { ok: false, code: "connect_failed", reason: "assert" };
    }
    let response;
    try {
      response = await rawRequest(checked, { method, body, headers: options.headers, timeoutMs: options.timeoutMs });
    } catch (error) {
      return { ok: false, code: classifyTransport(error), reason: error.code || "connect_failed" };
    }
    const location = headerValues(response, "location")[0];
    const redirect = [301, 302, 303, 307, 308].includes(response.statusCode);
    const follow = method === "GET" || method === "HEAD";
    if (!redirect || !location || !follow || hops >= maxRedirects) {
      return { ok: true, ...response, redirects: hops, finalUrl: current.href };
    }
    let next;
    try {
      next = nextUrl(current, location);
    } catch (error) {
      return { ok: false, code: "ssrf_blocked", reason: error.code || "bad_redirect" };
    }
    hops += 1;
    if (response.statusCode === 301 || response.statusCode === 302 || response.statusCode === 303) {
      method = "GET";
      body = undefined;
    }
    current = next;
  }
}

export function createContext(options = {}) {
  const lookup = options.lookup || cachedLookup();
  const base = {
    allowLoopback: options.allowLoopback === true,
    timeoutMs: options.timeoutMs || 8000,
    lookup,
  };
  const request = (url, extra = {}) => publicRequest(url, { ...base, ...extra, lookup });
  return {
    request,
    headers: headerValues,
    token: hasToken,
    mediaType,
    contentType,
    parseJson,
    blockBytes: headerBlockBytes,
    sha256: sha256Hex,
  };
}

export function canonicalJson(value) {
  if (value === null) return "null";
  const kind = typeof value;
  if (kind === "string" || kind === "boolean") return JSON.stringify(value);
  if (kind === "number") {
    if (!Number.isFinite(value)) throw new Error("non_finite");
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) return `[${value.map((item) => canonicalJson(item)).join(",")}]`;
  if (kind === "object") {
    const keys = Object.keys(value).sort();
    return `{${keys.map((key) => `${JSON.stringify(key)}:${canonicalJson(value[key])}`).join(",")}}`;
  }
  throw new Error("unsupported_json");
}

export function hashReceipt(receipt) {
  if (!receipt || typeof receipt !== "object" || Array.isArray(receipt)) throw new Error("receipt_object");
  if (Object.prototype.hasOwnProperty.call(receipt, "responseHash")) throw new Error("response_hash_inside_receipt");
  const receiptBytes = canonicalJson(receipt);
  return { receiptBytes, responseHash: keccak256Hex(receiptBytes) };
}

export function verifyReceiptHash(input) {
  const expected = String(input?.responseHash || "").toLowerCase();
  if (input?.receipt && Object.prototype.hasOwnProperty.call(input.receipt, "responseHash")) {
    return { match: false, error: "response_hash_inside_receipt" };
  }
  let bytes;
  if (typeof input?.receiptBytes === "string") bytes = input.receiptBytes;
  else bytes = canonicalJson(input?.receipt);
  const actual = keccak256Hex(bytes);
  return { match: actual === expected && /^0x[0-9a-f]{64}$/.test(expected), responseHash: actual };
}

function buildReceipt(verdict, failureCodes, protocols) {
  return {
    schema: "neomorphic.wire.doctor-receipt.v1",
    sellerPull: true,
    nonzero: false,
    settlementBacked: false,
    verdict,
    failureCodes,
    protocols,
    checks: {
      catalogSpecVersion: "0.9",
      headerBlockMaxBytes: HEADER_BLOCK_MAX,
      headerValueMaxBytes: VALUE_PASS_MAX,
    },
  };
}

export async function diagnose(input, options = {}) {
  const protocols = parseProtocols(options.protocols);
  const ctx = options.context || createContext(options);
  const protocolReports = {};
  const codes = [];
  let http = 0;
  let unreachable = 0;
  let blocked = 0;
  for (const protocol of protocols) {
    const report = await RUNNERS[protocol](input, ctx);
    protocolReports[protocol] = {
      outcome: report.outcome,
      failureCodes: [...(report.failureCodes || [])].sort(),
      reasons: [...(report.reasons || [])].sort(),
      metrics: report.metrics || {},
    };
    for (const code of report.failureCodes || []) codes.push(code);
    if (report.outcome === "http") http += 1;
    else if (report.outcome === "blocked") blocked += 1;
    else unreachable += 1;
  }
  const failureCodes = [...new Set(codes)].sort();
  const hard = failureCodes.filter((code) => !WARN_CODES.has(code));
  let verdict = "pass";
  if (blocked > 0 && http === 0) verdict = "fail";
  else if (http === 0 && unreachable > 0) verdict = "unreachable";
  else if (hard.length > 0) verdict = "fail";
  else if (failureCodes.length > 0) verdict = "warn";
  const receipt = buildReceipt(verdict, failureCodes, protocols);
  const hashed = hashReceipt(receipt);
  return {
    schema: "neomorphic.wire.doctor-report.v1",
    url: String(input),
    verdict,
    failureCodes,
    protocols: protocolReports,
    receipt,
    receiptBytes: hashed.receiptBytes,
    responseHash: hashed.responseHash,
  };
}

export function exitCodeFor(report, failOn = "fail") {
  if (!report) return 1;
  if (report.verdict === "pass") return 0;
  if (report.verdict === "warn") return failOn === "warn" ? 1 : 0;
  return 1;
}
