// SPDX-License-Identifier: MIT
// SEP-2127 discovery: canonical server card, legacy server card, and AI catalog.

const CARD_TYPE = "application/mcp-server-card+json";
const CATALOG_TYPE = "application/ai-catalog+json";

export function resolveMcpUrls(input) {
  const url = new URL(input);
  let path = url.pathname || "/";
  if (path.length > 1 && path.endsWith("/")) path = path.slice(0, -1);
  if (path.endsWith("/server-card")) {
    path = path.slice(0, -"/server-card".length);
    if (path === "") path = "/mcp";
  }
  if (path === "" || path === "/") path = "/mcp";
  const origin = url.origin;
  return {
    origin,
    endpoint: new URL(path, origin),
    card: new URL(`${path}/server-card`, origin),
    catalog: new URL("/.well-known/ai-catalog.json", origin),
    legacy: new URL("/.well-known/mcp/server-card.json", origin),
  };
}

function charsetOk(contentType) {
  return String(contentType || "").toLowerCase().replace(/\s+/g, "").includes("charset=utf-8");
}

function acaoStar(ctx, res) {
  const values = ctx.headers(res, "access-control-allow-origin");
  return values.length > 0 && values.every((value) => value.trim() === "*");
}

function allowsRead(ctx, res) {
  const allow = ctx.headers(res, "allow").join(",");
  const methods = ctx.headers(res, "access-control-allow-methods").join(",");
  const blob = `${allow},${methods}`.toLowerCase();
  return blob.includes("get") && blob.includes("head") && blob.includes("options");
}

function quotedSha(ctx, body) {
  return `"${ctx.sha256(body)}"`;
}

async function requestMethod(ctx, url, method, headers) {
  return ctx.request(url, {
    method,
    headers: {
      Accept: `${CARD_TYPE}, ${CATALOG_TYPE}, application/json`,
      ...headers,
    },
  });
}

function transportReason(res) {
  if (res.ok) return "";
  if (res.code === "ssrf_blocked") return "blocked";
  return "unreachable";
}

async function inspectStatic(ctx, url, label, expectType, validate) {
  const reasons = [];
  const get = await requestMethod(ctx, url, "GET");
  const transport = transportReason(get);
  if (transport) return { reasons: [`${label}_${transport}`], transport, etag: "" };
  if (get.statusCode !== 200) reasons.push(`${label}_status`);
  if (ctx.mediaType(get) !== expectType) reasons.push(`${label}_media`);
  if (!charsetOk(ctx.contentType(get))) reasons.push(`${label}_charset`);
  if (!acaoStar(ctx, get)) reasons.push(`${label}_acao`);
  const etag = (ctx.headers(get, "etag")[0] || "").trim();
  const expect = quotedSha(ctx, get.body);
  if (!/^"[0-9a-f]{64}"$/.test(etag) || etag !== expect) reasons.push(`${label}_etag`);
  const json = ctx.parseJson(get);
  if (!json || Array.isArray(json)) reasons.push(`${label}_json`);
  else reasons.push(...validate(json));

  const head = await requestMethod(ctx, url, "HEAD");
  if (!head.ok) reasons.push(`${label}_head_transport`);
  else {
    if (head.statusCode !== 200) reasons.push(`${label}_head_status`);
    if (head.body.length !== 0) reasons.push(`${label}_head_body`);
    if (ctx.mediaType(head) !== expectType) reasons.push(`${label}_head_media`);
    if (!charsetOk(ctx.contentType(head))) reasons.push(`${label}_head_charset`);
    if (!acaoStar(ctx, head)) reasons.push(`${label}_head_acao`);
    if ((ctx.headers(head, "etag")[0] || "").trim() !== etag || !etag) reasons.push(`${label}_head_etag`);
  }

  const options = await requestMethod(ctx, url, "OPTIONS");
  if (!options.ok) reasons.push(`${label}_options_transport`);
  else {
    if (options.statusCode !== 204) reasons.push(`${label}_options_status`);
    if (options.body.length !== 0) reasons.push(`${label}_options_body`);
    if (!acaoStar(ctx, options)) reasons.push(`${label}_options_acao`);
    if (!allowsRead(ctx, options)) reasons.push(`${label}_options_allow`);
  }

  if (get.ok && get.statusCode === 200 && etag) {
    const exact = await requestMethod(ctx, url, "GET", { "If-None-Match": etag });
    if (!exact.ok || exact.statusCode !== 304 || exact.body.length !== 0) reasons.push(`${label}_304`);
    else if ((ctx.headers(exact, "etag")[0] || "").trim() !== etag) reasons.push(`${label}_304_etag`);
    else if (!acaoStar(ctx, exact)) reasons.push(`${label}_304_acao`);
    const wild = await requestMethod(ctx, url, "GET", { "If-None-Match": "*" });
    if (!wild.ok || wild.statusCode !== 304 || wild.body.length !== 0) reasons.push(`${label}_304_star`);
  }
  return { reasons, transport: "http", etag };
}

function validateCatalog(json) {
  const reasons = [];
  if (json.specVersion !== "0.9") reasons.push("catalog_spec");
  if (!json.host || typeof json.host !== "object" || Array.isArray(json.host)) reasons.push("catalog_host");
  else if (typeof json.host.displayName !== "string" || json.host.displayName.length === 0) {
    reasons.push("catalog_display_name");
  }
  if (!Array.isArray(json.entries) || json.entries.length === 0) reasons.push("catalog_entries");
  else {
    for (const entry of json.entries) {
      if (!entry || typeof entry !== "object" || Array.isArray(entry)) {
        reasons.push("catalog_entry");
        continue;
      }
      if (typeof entry.identifier !== "string" || entry.identifier.length === 0) reasons.push("catalog_identifier");
      if (typeof entry.type !== "string" || entry.type.length === 0) reasons.push("catalog_type");
      const hasUrl = Object.prototype.hasOwnProperty.call(entry, "url");
      const hasData = Object.prototype.hasOwnProperty.call(entry, "data");
      if (hasUrl === hasData) reasons.push("catalog_url_xor_data");
      else if (hasUrl && (typeof entry.url !== "string" || entry.url.length === 0)) reasons.push("catalog_url");
      else if (hasData && (entry.data == null || typeof entry.data === "undefined")) reasons.push("catalog_data");
    }
  }
  return reasons;
}

function validateCard(json) {
  const reasons = [];
  if (Object.prototype.hasOwnProperty.call(json, "specVersion")) reasons.push("card_spec_version");
  if (typeof json.$schema !== "string" || json.$schema.length === 0) reasons.push("card_schema");
  if (typeof json.name !== "string" || json.name.length === 0) reasons.push("card_name");
  if (!Array.isArray(json.remotes) || json.remotes.length === 0) reasons.push("card_remotes");
  else {
    for (const remote of json.remotes) {
      if (!remote || typeof remote.type !== "string" || typeof remote.url !== "string") {
        reasons.push("card_remote");
      }
    }
  }
  return reasons;
}

export async function checkDiscovery(pageUrl, ctx) {
  let urls;
  try {
    urls = resolveMcpUrls(pageUrl);
  } catch {
    return {
      outcome: "blocked",
      failureCodes: ["ssrf_blocked"],
      reasons: ["invalid_url"],
      endpoint: null,
    };
  }
  const card = await inspectStatic(ctx, urls.card, "card", CARD_TYPE, validateCard);
  const legacy = await inspectStatic(ctx, urls.legacy, "legacy", CARD_TYPE, validateCard);
  const catalog = await inspectStatic(ctx, urls.catalog, "catalog", CATALOG_TYPE, validateCatalog);
  const parts = [card, legacy, catalog];
  if (parts.every((part) => part.transport === "blocked")) {
    return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["discovery_blocked"], endpoint: urls.endpoint.href };
  }
  if (parts.every((part) => part.transport === "unreachable")) {
    return { outcome: "unreachable", failureCodes: [], reasons: ["discovery_unreachable"], endpoint: urls.endpoint.href };
  }
  const failureCodes = [];
  if (card.reasons.length > 0 || legacy.reasons.length > 0) {
    failureCodes.push("sep2127_missing_canonical_server_card");
  }
  if (catalog.reasons.length > 0) failureCodes.push("sep2127_missing_ai_catalog");
  return {
    outcome: "http",
    failureCodes,
    reasons: [...card.reasons, ...legacy.reasons, ...catalog.reasons],
    endpoint: urls.endpoint.href,
    metrics: {
      serverCardOk: card.reasons.length === 0 ? 1 : 0,
      legacyOk: legacy.reasons.length === 0 ? 1 : 0,
      catalogOk: catalog.reasons.length === 0 ? 1 : 0,
    },
  };
}
