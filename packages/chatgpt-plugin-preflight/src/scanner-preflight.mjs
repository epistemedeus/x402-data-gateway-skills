// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import http from "node:http";
import https from "node:https";
import { isIP } from "node:net";
import { sha256Host } from "./anonymize.mjs";
import { auditTools } from "./safety-annotations.mjs";
import { ProbeError, pinTarget, assessAddress } from "./ssrf.mjs";
import { inspectString } from "./unicode-hygiene.mjs";

export { assessAddress };

export const QA_HEADER = "X-Pilot-QA";
export const QA_VALUE = "1";
export const USER_AGENT = "neomorphic-chatgpt-plugin-preflight/1.0";
const PROTOCOL = "2025-06-18";

const DNS_CODES = new Set(["ENOTFOUND", "EAI_AGAIN", "ENODATA", "EAI_NODATA"]);

export function probeHeaders(extra = {}) {
  return {
    [QA_HEADER]: QA_VALUE,
    "user-agent": USER_AGENT,
    accept: "application/json, text/event-stream",
    ...extra,
  };
}

export function classifySocket(error) {
  const code = String(error?.code || error?.cause?.code || "");
  const name = String(error?.name || "");
  const message = String(error?.message || "");
  if (code === "ssrf_blocked") return "ssrf_blocked";
  if (code === "dns_unresolved" || DNS_CODES.has(code)) return "dns_unresolved";
  if (code === "redirect_rejected") return "redirect_rejected";
  if (/CERT_|ERR_TLS|UNABLE_TO_|SELF_SIGNED|EPROTO|certificate|\bssl\b|\btls\b/i.test(`${code} ${message}`)) return "tls_failed";
  if (code === "ETIMEDOUT" || code === "ABORT_ERR" || name === "TimeoutError" || name === "AbortError" || /timeout/i.test(message)) {
    return "timeout";
  }
  return "connect_failed";
}

export function parseRpc(text) {
  const raw = String(text || "").replace(/^\uFEFF/, "").trim();
  if (!raw) return null;
  if (raw.startsWith("{") || raw.startsWith("[")) {
    try {
      return JSON.parse(raw);
    } catch {
      // Fall through to event stream framing.
    }
  }
  const messages = [];
  for (const line of raw.split(/\r?\n/)) {
    if (!line.startsWith("data:")) continue;
    const data = line.slice(5).trim();
    if (!data || data === "[DONE]") continue;
    try {
      messages.push(JSON.parse(data));
    } catch {
      // Ignore a non-JSON event line.
    }
  }
  return messages.find((message) => message && (message.result || message.error)) || messages.at(-1) || null;
}

export function readAiCatalog(doc) {
  const findings = [];
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) {
    return {
      accepted: false,
      catalog_spec_version: null,
      findings: [reader("$.ai-catalog", "AI catalog was not an object", "catalog_type")],
    };
  }
  let catalogSpecVersion = "other";
  if (doc.specVersion === "0.9" || doc.specVersion === "1.0") catalogSpecVersion = doc.specVersion;
  else {
    findings.push(reader("$.ai-catalog.specVersion", "AI catalog specVersion must be 0.9 or 1.0 on read", "catalog_spec_version"));
  }
  if (doc.host !== undefined) {
    if (!doc.host || typeof doc.host !== "object" || typeof doc.host.displayName !== "string" || doc.host.displayName.length === 0) {
      findings.push(reader("$.ai-catalog.host.displayName", "AI catalog host.displayName is required when host is present", "host_display_name"));
    }
  }
  if (!Array.isArray(doc.entries)) {
    findings.push(reader("$.ai-catalog.entries", "AI catalog entries must be an array", "entries"));
  } else {
    doc.entries.forEach((entry, index) => {
      const base = `$.ai-catalog.entries[${index}]`;
      if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
        findings.push(reader(base, "AI catalog entry must be an object", "entry_type"));
        return;
      }
      if (typeof entry.identifier !== "string" || entry.identifier.length === 0) {
        findings.push(reader(`${base}.identifier`, "AI catalog entry identifier is required", "identifier"));
      }
      if (typeof entry.type !== "string" || entry.type.length === 0) {
        findings.push(reader(`${base}.type`, "AI catalog entry type is required", "entry_type_field"));
      }
      if (entry.displayName !== undefined && typeof entry.displayName !== "string") {
        findings.push(reader(`${base}.displayName`, "AI catalog entry displayName must be a string when present", "display_name"));
      }
      const hasUrl = typeof entry.url === "string" && entry.url.length > 0;
      const hasData = entry.data !== undefined && entry.data !== null;
      if (hasUrl === hasData) {
        findings.push(reader(base, "AI catalog entry needs exactly one of url or data", "xor_url_data"));
      }
    });
  }
  return {
    accepted: findings.length === 0,
    catalog_spec_version: catalogSpecVersion,
    findings,
  };
}

export function readServerCard(doc) {
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) {
    return {
      accepted: false,
      has_spec_version: false,
      findings: [reader("$.server-card", "MCP server card was not an object", "server_card_type")],
    };
  }
  const hasSpecVersion = Object.prototype.hasOwnProperty.call(doc, "specVersion");
  const findings = [];
  if (hasSpecVersion) {
    findings.push(reader("$.server-card.specVersion", "MCP server card must omit specVersion", "server_card_spec_version"));
  }
  if (!doc.serverInfo && !doc.transport && !doc.protocolVersion) {
    findings.push(reader("$.server-card", "MCP server card is missing serverInfo, transport, or protocolVersion", "server_card_shape"));
  }
  return { accepted: findings.length === 0, has_spec_version: hasSpecVersion, findings };
}

function reader(path, message, reason) {
  return { code: "sep2127_reader", severity: "error", path, message, reason };
}

function scanner(path, message, reason) {
  return { code: "chatgpt_scanner_unreachable", severity: "error", path, message, reason };
}

function headerValue(headers, name) {
  const value = headers?.[name];
  if (Array.isArray(value)) return value.join(",");
  return value ? String(value) : "";
}

function corsOk(headers) {
  const origin = headerValue(headers, "access-control-allow-origin");
  if (!origin.trim()) return false;
  const methods = headerValue(headers, "access-control-allow-methods");
  if (!methods.trim()) return true;
  return /\bPOST\b|\*/i.test(methods);
}

function hostHeader(target) {
  const wrapped = target.hostname.includes(":") ? `[${target.hostname}]` : target.hostname;
  const defaultPort = target.protocol === "https:" ? 443 : 80;
  return target.port === defaultPort ? wrapped : `${wrapped}:${target.port}`;
}

function requestPinned(target, options) {
  const mod = target.protocol === "https:" ? https : http;
  const headers = { ...options.headers, host: hostHeader(target) };
  if (options.body) headers["content-length"] = String(Buffer.byteLength(options.body));
  const requestOptions = {
    host: target.address,
    family: target.family || isIP(target.address) || 4,
    port: target.port,
    method: options.method,
    path: target.path || "/",
    headers,
    timeout: options.timeoutMs,
    agent: false,
  };
  if (target.protocol === "https:") {
    requestOptions.rejectUnauthorized = true;
    if (!isIP(target.hostname)) requestOptions.servername = target.hostname;
  }
  return new Promise((resolve, reject) => {
    let settled = false;
    const done = (error, value) => {
      if (settled) return;
      settled = true;
      if (error) reject(error);
      else resolve(value);
    };
    const req = mod.request(requestOptions, (res) => {
      req.setTimeout(0);
      const redirect = res.statusCode >= 300 && res.statusCode < 400;
      if (redirect || options.headersOnly) {
        res.destroy();
        done(null, { status: res.statusCode, headers: res.headers, body: Buffer.alloc(0), redirect });
        return;
      }
      readLimited(res, options.limit || 262144, options.timeoutMs).then(
        (body) => done(null, { status: res.statusCode, headers: res.headers, body, redirect: false }),
        () => done(null, { status: res.statusCode, headers: res.headers, body: Buffer.alloc(0), redirect: false }),
      );
    });
    req.on("error", (error) => done(error));
    req.setTimeout(options.timeoutMs, () => {
      req.destroy(Object.assign(new Error("timeout"), { code: "ETIMEDOUT" }));
    });
    if (options.body) req.end(options.body);
    else req.end();
  });
}

function readLimited(res, limit, timeoutMs) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    let done = false;
    const finish = (error, buf) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      if (error) reject(error);
      else resolve(buf);
    };
    const timer = setTimeout(() => {
      res.destroy();
      finish(Object.assign(new Error("timeout"), { code: "ETIMEDOUT" }));
    }, timeoutMs);
    res.on("data", (chunk) => {
      size += chunk.length;
      if (size > limit) {
        const keep = chunk.length - (size - limit);
        if (keep > 0) chunks.push(chunk.subarray(0, keep));
        res.destroy();
        finish(null, Buffer.concat(chunks));
        return;
      }
      chunks.push(chunk);
    });
    res.on("end", () => finish(null, Buffer.concat(chunks)));
    res.on("error", (error) => finish(error.code === "ERR_STREAM_PREMATURE_CLOSE" ? null : error, Buffer.concat(chunks)));
  });
}

function blank(hostname, outcome, status = null) {
  return {
    kind: "remote-preflight",
    ok: false,
    finding_count: 1,
    findings: [scanner("$.remote", `Remote scan stopped (${outcome})`, outcome)],
    outcome,
    target_hash: sha256Host(hostname || "invalid-target"),
    http_status: status,
    initialize_ok: false,
    tools_list_ok: false,
    tool_count: 0,
    cors_ok: false,
    oauth_review_gap: false,
    catalog_spec_version: null,
    server_card_present: false,
    server_card_has_spec_version: false,
    server_card_accepted: false,
    safety_block: false,
  };
}

function outcomeFrom(error) {
  if (error instanceof ProbeError && (error.code === "ssrf_blocked" || error.code === "dns_unresolved" || error.code === "timeout")) {
    return error.code;
  }
  return classifySocket(error);
}

function budgetLeft(deadline, cap) {
  if (!Number.isFinite(deadline)) return cap;
  return Math.min(cap, deadline - Date.now());
}

async function postRpc(target, method, id, params, timeoutMs, extraHeaders = {}) {
  if (method !== "initialize" && method !== "tools/list") {
    throw new Error("post_method");
  }
  const body = JSON.stringify({ jsonrpc: "2.0", id, method, params });
  return requestPinned(target, {
    method: "POST",
    body,
    timeoutMs,
    headersOnly: false,
    limit: 262144,
    headers: probeHeaders({
      "content-type": "application/json",
      accept: "application/json, text/event-stream",
      "mcp-protocol-version": PROTOCOL,
      ...extraHeaders,
    }),
  });
}

function toolFindings(tools) {
  const entries = tools.slice(0, 200).map((tool, index) => ({ tool, path: `$.tools[${index}]` }));
  const findings = auditTools(entries);
  for (const entry of entries) {
    const name = inspectString(entry.tool?.name || "");
    const description = inspectString(entry.tool?.description || "");
    const codepoints = [...name.codepoints, ...description.codepoints].slice(0, 32);
    if (codepoints.length) {
      findings.push({
        code: "chatgpt_bidi_or_control_char",
        severity: "error",
        path: entry.path,
        message: "Tool name or description contains invisible or control characters",
        codepoints,
      });
    }
  }
  return findings;
}

function jsonDocument(res) {
  if (!res || res.redirect || res.status < 200 || res.status >= 300) return null;
  const type = headerValue(res.headers, "content-type");
  const text = res.body.toString("utf8").trim();
  if (!/json/i.test(type) && !text.startsWith("{") && !text.startsWith("[")) return null;
  try {
    return JSON.parse(text);
  } catch {
    return { invalid: true };
  }
}

export async function scanRemote(urlString, options = {}) {
  const primaryTimeout = options.timeoutMs || 8000;
  const extraTimeout = options.supplementalTimeoutMs || primaryTimeout;
  const deadline = Number.isFinite(options.deadline) ? options.deadline : Infinity;
  let target;
  try {
    target = await pinTarget(urlString, options);
  } catch (error) {
    return blank(error.hostname, outcomeFrom(error));
  }
  let initRes;
  try {
    const timeoutMs = budgetLeft(deadline, primaryTimeout);
    if (timeoutMs < 250) return blank(target.hostname, "timeout");
    initRes = await postRpc(target, "initialize", 1, {
      protocolVersion: PROTOCOL,
      capabilities: {},
      clientInfo: { name: "chatgpt-plugin-preflight", version: "1.0.0" },
    }, timeoutMs);
  } catch (error) {
    return blank(target.hostname, outcomeFrom(error));
  }
  if (initRes.redirect) return blank(target.hostname, "redirect_rejected", initRes.status);

  const findings = [];
  const initRpc = parseRpc(initRes.body.toString("utf8"));
  const initializeOk = initRes.status >= 200 && initRes.status < 300 && Boolean(initRpc?.result) && !initRpc.error;
  let tools = [];
  let toolsListOk = false;
  if (initRes.status >= 200 && initRes.status < 300) {
    try {
      const timeoutMs = budgetLeft(deadline, extraTimeout);
      if (timeoutMs >= 250) {
        const session = headerValue(initRes.headers, "mcp-session-id");
        const extra = session ? { "mcp-session-id": session } : {};
        const listed = await postRpc(target, "tools/list", 2, {}, timeoutMs, extra);
        if (!listed.redirect) {
          const rpc = parseRpc(listed.body.toString("utf8"));
          if (listed.status >= 200 && listed.status < 300 && Array.isArray(rpc?.result?.tools) && !rpc.error) {
            tools = rpc.result.tools;
            toolsListOk = true;
          }
          if (corsOk(listed.headers)) findings.cors = true;
        }
      }
    } catch {
      toolsListOk = false;
    }
  }

  let cors = corsOk(initRes.headers) || Boolean(findings.cors);
  let corsChecked = cors;
  for (const method of ["OPTIONS", "HEAD", "GET"]) {
    const timeoutMs = budgetLeft(deadline, extraTimeout);
    if (timeoutMs < 250) break;
    try {
      const headers = method === "OPTIONS"
        ? probeHeaders({
          origin: "https://chatgpt.com",
          "access-control-request-method": "POST",
          "access-control-request-headers": "content-type, accept, mcp-protocol-version",
          accept: "*/*",
        })
        : probeHeaders();
      const res = await requestPinned(target, { method, timeoutMs, headersOnly: true, headers });
      corsChecked = true;
      if (!res.redirect && corsOk(res.headers)) cors = true;
    } catch {
      // A supplemental timeout does not move a reached host into the timeout bucket.
    }
  }

  let catalogSpec = null;
  const catalogTimeout = budgetLeft(deadline, extraTimeout);
  if (catalogTimeout >= 250) {
    try {
      const res = await requestPinned({ ...target, path: "/.well-known/ai-catalog.json" }, {
        method: "GET",
        timeoutMs: catalogTimeout,
        headersOnly: false,
        limit: 65536,
        headers: probeHeaders({ accept: "application/ai-catalog+json, application/json" }),
      });
      const doc = jsonDocument(res);
      if (doc?.invalid) {
        findings.push(reader("$.ai-catalog", "AI catalog JSON was not valid", "catalog_json"));
      } else if (doc) {
        const read = readAiCatalog(doc);
        catalogSpec = read.catalog_spec_version;
        findings.push(...read.findings);
      }
    } catch {
      catalogSpec = null;
    }
  }

  let serverCardPresent = false;
  let serverCardSpec = false;
  let serverCardAccepted = false;
  const cardTimeout = budgetLeft(deadline, extraTimeout);
  if (cardTimeout >= 250) {
    try {
      const res = await requestPinned({ ...target, path: "/.well-known/mcp/server-card.json" }, {
        method: "GET",
        timeoutMs: cardTimeout,
        headersOnly: false,
        limit: 65536,
        headers: probeHeaders({ accept: "application/mcp-server-card+json, application/json" }),
      });
      const doc = jsonDocument(res);
      if (doc?.invalid) {
        serverCardPresent = true;
        findings.push(reader("$.server-card", "MCP server card JSON was not valid", "server_card_json"));
      } else if (doc) {
        serverCardPresent = true;
        const read = readServerCard(doc);
        serverCardSpec = read.has_spec_version;
        serverCardAccepted = read.accepted;
        findings.push(...read.findings);
      }
    } catch {
      serverCardPresent = false;
    }
  }

  let oauthGap = false;
  if (initRes.status === 401) {
    const hasAuth = headerValue(initRes.headers, "www-authenticate").trim().length > 0;
    let metadataOk = false;
    const paths = ["/.well-known/oauth-protected-resource"];
    if (target.path && target.path !== "/") {
      const suffix = target.path.split("?")[0].replace(/^\//, "");
      if (suffix) paths.push(`/.well-known/oauth-protected-resource/${suffix}`);
    }
    for (const path of paths) {
      const timeoutMs = budgetLeft(deadline, extraTimeout);
      if (timeoutMs < 250 || metadataOk) break;
      try {
        const res = await requestPinned({ ...target, path }, {
          method: "GET",
          timeoutMs,
          headersOnly: false,
          limit: 65536,
          headers: probeHeaders({ accept: "application/json" }),
        });
        const doc = jsonDocument(res);
        if (doc && !doc.invalid && typeof doc.resource === "string" && doc.resource.length > 0) metadataOk = true;
      } catch {
        metadataOk = false;
      }
    }
    oauthGap = !(hasAuth && metadataOk);
    if (oauthGap) {
      findings.push({
        code: "chatgpt_oauth_review_gap",
        severity: "error",
        path: "$.oauth",
        message: "HTTP 401 did not include both WWW-Authenticate and protected-resource metadata",
        reason: "oauth_review_gap",
      });
    }
  } else if (!initializeOk) {
    findings.push(scanner("$.initialize", "MCP initialize did not complete", "initialize"));
  } else if (!toolsListOk) {
    findings.push(scanner("$.tools", "MCP tools/list did not complete", "tools_list"));
  }

  if (corsChecked && !cors) findings.push(scanner("$.cors", "OPTIONS did not advertise CORS for POST", "cors"));
  const safety = toolsListOk ? toolFindings(tools) : [];
  findings.push(...safety);
  delete findings.cors;

  return {
    kind: "remote-preflight",
    ok: findings.length === 0,
    finding_count: findings.length,
    findings,
    outcome: "checked",
    target_hash: sha256Host(target.hostname),
    http_status: initRes.status,
    initialize_ok: initializeOk,
    tools_list_ok: toolsListOk,
    tool_count: tools.length,
    cors_ok: cors,
    oauth_review_gap: oauthGap,
    catalog_spec_version: catalogSpec,
    server_card_present: serverCardPresent,
    server_card_has_spec_version: serverCardSpec,
    server_card_accepted: serverCardAccepted,
    safety_block: safety.length > 0,
  };
}

export async function fetchDocument(urlString, options = {}) {
  const target = await pinTarget(urlString, options);
  const res = await requestPinned(target, {
    method: "GET",
    timeoutMs: options.timeoutMs || 8000,
    headersOnly: false,
    limit: 262144,
    headers: probeHeaders({ accept: "application/json" }),
  });
  if (res.redirect) return { redirect: true, status: res.status, json: null };
  const text = res.body.toString("utf8");
  try {
    return { redirect: false, status: res.status, json: JSON.parse(text) };
  } catch {
    return { redirect: false, status: res.status, json: null };
  }
}
