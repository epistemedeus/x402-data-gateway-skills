// Zero-PII attribution guards. Fail closed on the same classes as the audited kit.
// No node:* imports.

import { base64UrlToBytes, sha256Base64Url } from "./sha256.mjs";

export class AttributionError extends Error {
  constructor(code) {
    super(code);
    this.name = "AttributionError";
    this.code = code;
  }
}

export const FORBIDDEN_PII_KEYS = Object.freeze([
  "ip",
  "email",
  "phone",
  "wallet",
  "payer",
  "payTo",
  "fromAddress",
  "toAddress",
  "source_ips",
  "creation_ip",
  "user_agent",
  "raw_query",
  "kya_sub",
  "kya_hid",
  "traceparent",
  "nonce",
  "userId",
]);

export function normalizeForbiddenKey(name) {
  return String(name).toLowerCase().replace(/[_-]/g, "");
}

const FORBIDDEN_NORM = new Set(FORBIDDEN_PII_KEYS.map(normalizeForbiddenKey));

export const PRIVATE_JWK_FIELDS = Object.freeze(["d", "p", "q", "dp", "dq", "qi", "oth", "k"]);
const PRIVATE_JWK = new Set(PRIVATE_JWK_FIELDS);

export const STRIPE_METADATA_KEYS = Object.freeze([
  "attr_first",
  "attr_last",
  "attr_mcp_client",
  "attr_landing",
  "attr_ai_flag",
  "hop",
  "ref",
  "journey_id",
  "brand",
  "stage",
  "channel",
]);

const STRIPE_METADATA_KEY_SET = new Set(STRIPE_METADATA_KEYS);
const QA_HEADER = "x-pilot-qa";
const WELL_KNOWN = "/.well-known/http-message-signatures-directory";
const DIRECTORY_KEY_LIMIT = 100;
const DIRECTORY_BYTE_LIMIT = 64000;
const TX_RE = /^0x[0-9a-f]{64}$/;
const SETTLEMENT_RE = /^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$/;
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const IPV4_RE = /\b(?:\d{1,3}\.){3}\d{1,3}\b/;
const EVM_ADDRESS_RE = /0x[0-9a-fA-F]{40}\b/;
const INVISIBLE_CLASS = "\\u00AD\\u034F\\u061C\\u115F\\u1160\\u17B4\\u17B5\\u180E\\u200B-\\u200F\\u202A-\\u202E\\u2060-\\u2064\\u2066-\\u206F\\uFEFF";
const INVISIBLE_RE = new RegExp(`[${INVISIBLE_CLASS}]`, "g");
const INVISIBLE_TEST_RE = new RegExp(`[${INVISIBLE_CLASS}]`);

const LEDGER_FIELDS = [
  "schema",
  "accepted",
  "isReceipt",
  "ledger",
  "partition",
  "buyerMetrics",
  "qaExcluded",
  "falseEdgesAdmitted",
  "stage",
  "evidenceTier",
  "livemode",
  "privacy",
  "settlement_id",
  "tx_hash",
  "reason",
];

export const SETTLEMENT_ENTRYPOINTS = Object.freeze([
  "canonicalSettlementId",
  "canonicalTxHash",
  "normalizeSettlementRefs",
  "classifyX402Settlement",
  "acceptStripeSettlement",
  "buildAttributionEvent",
  "createLedger",
]);

function privacy(qa) {
  return { rawIpStored: false, piiStored: false, qaExcluded: qa === true };
}

function forbiddenKey(name) {
  if (name == null) return false;
  const normalized = normalizeForbiddenKey(name);
  if (normalized.length === 0) return false;
  return FORBIDDEN_NORM.has(normalized);
}

export function assertNoForbiddenPii(value, seen = new Set()) {
  if (value == null || typeof value !== "object") return;
  if (seen.has(value)) return;
  seen.add(value);
  if (Array.isArray(value)) {
    for (const item of value) assertNoForbiddenPii(item, seen);
    return;
  }
  for (const key of Object.keys(value)) {
    if (forbiddenKey(key)) throw new AttributionError("forbidden_pii");
    assertNoForbiddenPii(value[key], seen);
  }
}

function stripInvisibles(value) {
  return value.replace(INVISIBLE_RE, "");
}

function canonicalizeVisible(value) {
  if (typeof value !== "string") throw new AttributionError("invalid_canonical_ref");
  const normalized = stripInvisibles(value.normalize("NFKC")).trim();
  if (normalized.length === 0) throw new AttributionError("invalid_canonical_ref");
  if (INVISIBLE_TEST_RE.test(normalized) || /\s/u.test(normalized)) {
    throw new AttributionError("invalid_canonical_ref");
  }
  return normalized;
}

export function canonicalTxHash(value) {
  const token = canonicalizeVisible(value).toLowerCase();
  if (!TX_RE.test(token)) throw new AttributionError("invalid_canonical_ref");
  return token;
}

export function canonicalSettlementId(value) {
  const token = canonicalizeVisible(value);
  if (!SETTLEMENT_RE.test(token)) throw new AttributionError("invalid_canonical_ref");
  if (forbiddenKey(token)) throw new AttributionError("invalid_canonical_ref");
  return token;
}

export function normalizeSettlementRefs(input) {
  if (input == null || typeof input !== "object" || Array.isArray(input)) {
    throw new AttributionError("invalid_canonical_ref");
  }
  const out = {};
  if (input.settlement_id != null && input.settlement_id !== "") {
    out.settlement_id = canonicalSettlementId(input.settlement_id);
  }
  const txSource = input.tx_hash != null && input.tx_hash !== "" ? input.tx_hash : input.transaction;
  if (txSource != null && txSource !== "") out.tx_hash = canonicalTxHash(txSource);
  return out;
}

function headerValue(headers, name) {
  if (headers == null) return undefined;
  const want = name.toLowerCase();
  if (typeof headers.get === "function") {
    const direct = headers.get(name);
    const lower = headers.get(want);
    const picked = direct == null ? lower : direct;
    return picked == null ? undefined : String(picked).trim();
  }
  if (Array.isArray(headers)) return undefined;
  for (const [key, raw] of Object.entries(headers)) {
    if (key.toLowerCase() !== want) continue;
    if (Array.isArray(raw)) {
      if (raw.length !== 1) return undefined;
      return String(raw[0]).trim();
    }
    if (raw == null) return undefined;
    return String(raw).trim();
  }
  return undefined;
}

export function isPilotQa(headers) {
  return headerValue(headers, QA_HEADER) === "1";
}

export function isQaRequest(headers) {
  return isPilotQa(headers);
}

function decisionBase(extra) {
  return {
    schema: "agent-rail.attribution-event.v1",
    accepted: false,
    isReceipt: false,
    ledger: "none",
    partition: "none",
    buyerMetrics: false,
    qaExcluded: false,
    falseEdgesAdmitted: 0,
    stage: "quote_402",
    privacy: privacy(false),
    ...extra,
  };
}

export function classifyQuote(input = {}) {
  if (input && typeof input === "object") assertNoForbiddenPii(input);
  const claimed = input.isReceipt === true || input.paid === true || input.verified === true
    || input.payment_status === "paid" || input.success === true;
  return decisionBase({
    accepted: input.isReceipt !== true,
    httpStatus: 402,
    isReceipt: false,
    reason: claimed ? "false_edge_quote" : undefined,
    stage: "quote_402",
    falseEdgesAdmitted: 0,
    buyerMetrics: false,
  });
}

function qaPartition(headers, input, context) {
  return isPilotQa(headers) || input.partition === "qa" || context.partition === "qa";
}

export function buildAttributionEvent(input, context = {}) {
  if (input == null || typeof input !== "object" || Array.isArray(input)) {
    throw new AttributionError("attribution_body");
  }
  if (Object.prototype.hasOwnProperty.call(input, "headers")) throw new AttributionError("forbidden_pii");
  assertNoForbiddenPii(input);
  const headers = context.headers;
  const qa = qaPartition(headers, input, context);
  const status = input.httpStatus ?? input.status;
  if (status === 402 || input.stage === "quote_402") {
    const quote = classifyQuote(input);
    return {
      ...quote,
      partition: qa ? "qa" : "none",
      qaExcluded: qa,
      buyerMetrics: false,
      privacy: privacy(qa),
    };
  }
  const refs = normalizeSettlementRefs(input);
  const livemode = input.livemode;
  const stripeShaped = input.payment_status != null || livemode != null || input.webhookVerified != null
    || context.webhookVerified != null;
  if (livemode === false && !qa) {
    return decisionBase({
      accepted: false,
      reason: "livemode_false",
      isReceipt: false,
      livemode: false,
      ledger: "none",
      partition: "none",
      buyerMetrics: false,
      falseEdgesAdmitted: 0,
    });
  }
  if (stripeShaped && livemode !== true && livemode !== false) {
    return decisionBase({
      accepted: false,
      reason: "livemode_missing",
      isReceipt: false,
      buyerMetrics: false,
    });
  }
  const paid = input.success === true || input.payment_status === "paid" || input.paid === true;
  const webhookOk = !stripeShaped || context.webhookVerified === true || input.webhookVerified === true;
  const structurallyVerified = paid
    && (refs.tx_hash != null || refs.settlement_id != null)
    && input.verified !== false
    && webhookOk;
  if (input.isReceipt === true && !structurallyVerified) {
    return decisionBase({
      accepted: false,
      isReceipt: false,
      reason: "false_edge_unverified",
      falseEdgesAdmitted: 0,
      ...refs,
      partition: qa || livemode === false ? "qa" : "live",
      qaExcluded: qa || livemode === false,
      buyerMetrics: false,
      privacy: privacy(qa || livemode === false),
    });
  }
  const partition = qa || livemode === false ? "qa" : "live";
  const receipt = structurallyVerified;
  return {
    schema: "agent-rail.attribution-event.v1",
    accepted: true,
    isReceipt: receipt,
    ledger: receipt ? partition : "none",
    partition,
    buyerMetrics: receipt && partition === "live",
    qaExcluded: partition === "qa",
    falseEdgesAdmitted: 0,
    stage: receipt ? "paid_settlement" : "checkout_start",
    livemode: livemode === undefined ? undefined : livemode === true,
    privacy: privacy(partition === "qa"),
    ...refs,
  };
}

export function classifyX402Settlement(body, context = {}) {
  if (body == null || typeof body !== "object" || Array.isArray(body)) {
    throw new AttributionError("settlement_body");
  }
  assertNoForbiddenPii(body);
  const status = body.httpStatus ?? context.httpStatus ?? (body.success == null ? 402 : 200);
  if (status === 402 || body.stage === "quote_402") {
    return classifyQuote({ ...body, httpStatus: 402 });
  }
  return buildAttributionEvent({
    success: body.success === true,
    transaction: body.transaction,
    tx_hash: body.tx_hash,
    settlement_id: body.settlement_id,
    verified: body.verified,
    isReceipt: body.isReceipt,
    httpStatus: status,
    livemode: body.livemode,
  }, context);
}

export function acceptStripeSettlement(event, headers, options = {}) {
  if (event == null || typeof event !== "object" || Array.isArray(event)) {
    throw new AttributionError("stripe_event");
  }
  const obj = event.data && event.data.object && typeof event.data.object === "object"
    ? event.data.object
    : event;
  if (obj.metadata) assertNoForbiddenPii(obj.metadata);
  if (event.metadata && event.metadata !== obj.metadata) assertNoForbiddenPii(event.metadata);
  const flags = [event.livemode, obj.livemode].filter((value) => value !== undefined);
  let livemode;
  if (flags.length === 0) livemode = undefined;
  else if (flags.some((value) => value === false)) livemode = false;
  else if (flags.every((value) => value === true)) livemode = true;
  else livemode = undefined;
  const type = typeof event.type === "string" ? event.type : "";
  const paid = obj.payment_status === "paid"
    || (type === "invoice.paid" && obj.status === "paid")
    || (obj.paid === true && obj.status === "succeeded");
  return buildAttributionEvent({
    settlement_id: obj.id,
    payment_status: paid ? "paid" : obj.payment_status,
    paid,
    success: paid,
    livemode,
    verified: options.webhookVerified === true,
    webhookVerified: options.webhookVerified === true,
    httpStatus: 200,
    metadata: obj.metadata && typeof obj.metadata === "object" ? { ...obj.metadata } : undefined,
  }, { headers, webhookVerified: options.webhookVerified === true });
}

function metadataValue(value) {
  if (typeof value === "string") return value;
  if (typeof value === "boolean" || (typeof value === "number" && Number.isFinite(value))) return String(value);
  throw new AttributionError("stripe_metadata");
}

export function containsIdentityMarker(value) {
  const folded = value.normalize("NFKC");
  return value.includes("@")
    || folded.includes("@")
    || IPV4_RE.test(value)
    || IPV4_RE.test(folded)
    || EVM_ADDRESS_RE.test(value)
    || EVM_ADDRESS_RE.test(folded);
}

function record(value) {
  if (value == null || typeof value !== "object" || Array.isArray(value)) return null;
  return value;
}

function assertAllowlistedMetadata(metadata) {
  const source = record(metadata);
  if (!source) return;
  for (const [key, raw] of Object.entries(source)) {
    if (!STRIPE_METADATA_KEY_SET.has(key) || raw == null) continue;
    if (containsIdentityMarker(metadataValue(raw))) throw new AttributionError("stripe_metadata");
  }
}

function mergedMetadata(prior, attribution) {
  const base = record(prior) || {};
  assertNoForbiddenPii(base);
  assertAllowlistedMetadata(base);
  const next = { ...base, ...attribution };
  assertNoForbiddenPii(next);
  assertAllowlistedMetadata(next);
  return next;
}

function mergedChild(source, key, attributionMetadata) {
  const child = record(source[key]) || {};
  return { ...child, metadata: mergedMetadata(child.metadata, attributionMetadata) };
}

export function stripeDualMetadata(fields) {
  if (fields == null || typeof fields !== "object" || Array.isArray(fields)) {
    throw new AttributionError("stripe_metadata");
  }
  assertNoForbiddenPii(fields);
  const metadata = {};
  for (const [key, raw] of Object.entries(fields)) {
    if (!STRIPE_METADATA_KEY_SET.has(key)) throw new AttributionError("stripe_metadata");
    if (forbiddenKey(key)) throw new AttributionError("forbidden_pii");
    const value = metadataValue(raw);
    if (value.length === 0 || value.length > 500 || containsIdentityMarker(value)) {
      throw new AttributionError("stripe_metadata");
    }
    if (key === "hop" && !["0", "1", "2"].includes(value)) throw new AttributionError("stripe_metadata");
    if (key === "ref") {
      const ref = canonicalizeVisible(value).toLowerCase();
      if (!UUID_RE.test(ref)) throw new AttributionError("stripe_metadata");
      metadata[key] = ref;
      continue;
    }
    if (!/^[A-Za-z0-9_.:/-]{1,500}$/.test(value)) throw new AttributionError("stripe_metadata");
    metadata[key] = value;
  }
  const copy = () => ({ ...metadata });
  return {
    metadata: copy(),
    payment_intent_data: { metadata: copy() },
    subscription_data: { metadata: copy() },
    invoice_creation: { invoice_data: { metadata: copy() } },
  };
}

function invoiceMerge(source, attributionMetadata) {
  const existing = record(source.invoice_creation) || {};
  const invoiceData = record(existing.invoice_data) || {};
  return {
    enabled: true,
    ...existing,
    invoice_data: {
      ...invoiceData,
      metadata: mergedMetadata(invoiceData.metadata, attributionMetadata),
    },
  };
}

export function applyStripeCheckoutAttribution(params, fields) {
  const dual = stripeDualMetadata(fields);
  const source = record(params) || {};
  const next = { ...source, metadata: mergedMetadata(source.metadata, dual.metadata) };
  if (source.mode === "subscription") {
    return {
      ...next,
      subscription_data: mergedChild(source, "subscription_data", dual.subscription_data.metadata),
    };
  }
  if (source.mode === "payment") {
    return {
      ...next,
      payment_intent_data: mergedChild(source, "payment_intent_data", dual.payment_intent_data.metadata),
      invoice_creation: invoiceMerge(source, dual.invoice_creation.invoice_data.metadata),
    };
  }
  return {
    ...next,
    payment_intent_data: mergedChild(source, "payment_intent_data", dual.payment_intent_data.metadata),
    subscription_data: mergedChild(source, "subscription_data", dual.subscription_data.metadata),
    invoice_creation: invoiceMerge(source, dual.invoice_creation.invoice_data.metadata),
  };
}

function hasPrivateJwkField(key) {
  for (const field of PRIVATE_JWK) {
    if (Object.hasOwn(key, field)) return true;
  }
  return false;
}

function jwkThumbprint(jwk) {
  return sha256Base64Url(JSON.stringify({ crv: jwk.crv, kty: jwk.kty, x: jwk.x }));
}

export function ed25519JwkThumbprint(jwk) {
  if (!jwk || typeof jwk !== "object") throw new AttributionError("jwk_x");
  if (hasPrivateJwkField(jwk)) throw new AttributionError("jwk_private_field");
  if (jwk.kty !== "OKP" || jwk.crv !== "Ed25519" || typeof jwk.x !== "string") {
    throw new AttributionError("jwk_x");
  }
  return jwkThumbprint(jwk);
}

export function readDirectoryJwks(json) {
  const list = Array.isArray(json) ? json : json && Array.isArray(json.keys) ? json.keys : null;
  if (!list || list.length === 0 || list.length > DIRECTORY_KEY_LIMIT) {
    return { ok: false, reason: "directory_jwks" };
  }
  for (const key of list) {
    if (!key || typeof key !== "object") continue;
    if (hasPrivateJwkField(key)) return { ok: false, reason: "jwk_private_field" };
  }
  const keys = [];
  for (const key of list) {
    if (!key || typeof key !== "object") return { ok: false, reason: "directory_jwks" };
    if (key.kty !== "OKP" || key.crv !== "Ed25519" || typeof key.x !== "string") continue;
    let decoded;
    try {
      decoded = base64UrlToBytes(key.x);
    } catch {
      return { ok: false, reason: "jwk_x" };
    }
    if (decoded.length !== 32) return { ok: false, reason: "jwk_x" };
    const thumbprint = jwkThumbprint(key);
    if (key.kid != null && key.kid !== thumbprint) return { ok: false, reason: "jwk_kid" };
    keys.push({ x: key.x, crv: "Ed25519", kty: "OKP", thumbprint });
  }
  if (keys.length === 0) return { ok: false, reason: "jwk_ed25519_missing" };
  return { ok: true, keys };
}

function isBlockedAddress(host) {
  if (host.includes(":")) return true;
  const match = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(host);
  if (!match) return false;
  const parts = match.slice(1).map((part) => Number(part));
  if (parts.some((part) => part > 255)) return true;
  const [a, b] = parts;
  if (a === 0 || a === 10 || a === 127) return true;
  if (a === 169 && b === 254) return true;
  if (a === 172 && b >= 16 && b <= 31) return true;
  if (a === 192 && b === 168) return true;
  if (a === 100 && b >= 64 && b <= 127) return true;
  if (a >= 224) return true;
  return false;
}

function checkHttpsUrl(input) {
  if (typeof input !== "string" || input.length === 0 || input.length > 2048) {
    return { ok: false, reason: "signature_agent_unparsed" };
  }
  let url;
  try {
    url = new URL(input);
  } catch {
    return { ok: false, reason: "signature_agent_unparsed" };
  }
  if (url.username || url.password) return { ok: false, reason: "signature_agent_host" };
  if (url.protocol !== "https:") return { ok: false, reason: "signature_agent_not_https" };
  const host = url.hostname.replace(/\.+$/g, "").toLowerCase();
  if (!host || host === "localhost" || host.endsWith(".localhost") || host.endsWith(".local")) {
    return { ok: false, reason: "signature_agent_host" };
  }
  if (isBlockedAddress(host)) return { ok: false, reason: "signature_agent_host" };
  const path = url.pathname.replace(/\/+$/g, "") || "/";
  if (path !== "/" && path !== WELL_KNOWN) return { ok: false, reason: "signature_agent_path" };
  return { ok: true, origin: url.origin, path, host };
}

export function parseSignatureAgent(raw) {
  if (typeof raw !== "string") return { ok: false, reason: "signature_agent_absent", headerForm: "absent" };
  const value = raw.replace(/^[ \t]+|[ \t]+$/g, "");
  if (value.length === 0) return { ok: false, reason: "signature_agent_absent", headerForm: "absent" };
  if (value.startsWith("\"") && value.endsWith("\"") && !value.slice(1, -1).includes("\"")) {
    const checked = checkHttpsUrl(value.slice(1, -1));
    if (!checked.ok) return { ok: false, reason: checked.reason, headerForm: "sf_string" };
    return {
      ok: true,
      headerForm: "sf_string",
      memberUrl: value.slice(1, -1),
      agentUrl: checked.path === WELL_KNOWN ? `${checked.origin}${checked.path}` : checked.origin,
      memberKey: null,
      host: checked.host,
    };
  }
  const dict = /^([A-Za-z*][A-Za-z0-9_.*-]*)="(https:\/\/[^"]+)"$/.exec(value);
  if (dict) {
    const checked = checkHttpsUrl(dict[2]);
    if (!checked.ok) return { ok: false, reason: checked.reason, headerForm: "dictionary" };
    return {
      ok: true,
      headerForm: "dictionary",
      memberUrl: dict[2],
      agentUrl: checked.path === WELL_KNOWN ? `${checked.origin}${checked.path}` : checked.origin,
      memberKey: dict[1],
      host: checked.host,
    };
  }
  if (value.includes("http://")) return { ok: false, reason: "signature_agent_not_https", headerForm: "absent" };
  return { ok: false, reason: "signature_agent_unparsed", headerForm: "absent" };
}

export function directoryUrlForAgent(agentUrl) {
  const checked = checkHttpsUrl(agentUrl);
  if (!checked.ok) throw new AttributionError(checked.reason);
  return `${checked.origin}${WELL_KNOWN}`;
}

export async function fetchSignatureDirectory(agentUrl, options = {}) {
  const directoryUrl = directoryUrlForAgent(agentUrl);
  const fetchImpl = options.fetch || globalThis.fetch;
  let response;
  try {
    response = await fetchImpl(directoryUrl, {
      method: "GET",
      redirect: "error",
      headers: { accept: "application/json" },
    });
  } catch (error) {
    const message = String(error && error.message ? error.message : error).toLowerCase();
    if (message.includes("redirect")) return { ok: false, reason: "signature_redirect" };
    return { ok: false, reason: "directory_fetch" };
  }
  if (response.status >= 300 && response.status < 400) return { ok: false, reason: "signature_redirect" };
  if (!response.ok) return { ok: false, reason: "directory_status" };
  const text = await response.text();
  if (text.length > DIRECTORY_BYTE_LIMIT) return { ok: false, reason: "directory_jwks" };
  try {
    return readDirectoryJwks(JSON.parse(text));
  } catch (error) {
    if (error instanceof AttributionError) return { ok: false, reason: error.code };
    return { ok: false, reason: "directory_jwks" };
  }
}

export function createLedger() {
  const rows = [];
  return {
    commit(recordInput) {
      if (recordInput == null || typeof recordInput !== "object") throw new AttributionError("attribution_body");
      assertNoForbiddenPii(recordInput);
      const qa = recordInput.partition === "qa" || recordInput.qaExcluded === true;
      if (recordInput.httpStatus === 402 || recordInput.stage === "quote_402") {
        if (recordInput.isReceipt === true) throw new AttributionError("false_edge_quote");
      }
      if (recordInput.livemode === false && !qa) throw new AttributionError("livemode_false");
      const refs = normalizeSettlementRefs(recordInput);
      const partition = qa ? "qa" : "live";
      const receipt = recordInput.isReceipt === true
        && (refs.tx_hash != null || refs.settlement_id != null)
        && recordInput.livemode !== false;
      const stored = {};
      for (const field of LEDGER_FIELDS) {
        if (recordInput[field] !== undefined && field !== "settlement_id" && field !== "tx_hash") {
          stored[field] = recordInput[field];
        }
      }
      stored.schema = "agent-rail.attribution-event.v1";
      stored.settlement_id = refs.settlement_id;
      stored.tx_hash = refs.tx_hash;
      stored.partition = partition;
      stored.ledger = partition;
      stored.qaExcluded = partition === "qa";
      stored.isReceipt = receipt;
      stored.buyerMetrics = receipt && partition === "live";
      stored.falseEdgesAdmitted = 0;
      stored.privacy = privacy(partition === "qa");
      if (stored.livemode === false && partition !== "qa") throw new AttributionError("livemode_false");
      rows.push(stored);
      return stored;
    },
    buyerMetrics() {
      return rows.filter((row) => row.buyerMetrics === true
        && row.partition === "live"
        && row.qaExcluded !== true
        && row.isReceipt === true
        && row.livemode !== false);
    },
    qaRows() {
      return rows.filter((row) => row.partition === "qa");
    },
    falseEdgesAdmitted() {
      return 0;
    },
  };
}

export function createAttributionMiddleware() {
  return function agentRailAttribution(req, _res, next) {
    try {
      const headers = req && req.headers ? req.headers : {};
      const qa = isPilotQa(headers);
      const body = req && req.body && typeof req.body === "object" ? req.body : null;
      const quote = body && (body.httpStatus === 402 || body.stage === "quote_402")
        ? classifyQuote(body)
        : null;
      const record = quote
        ? { ...quote, partition: qa ? "qa" : "none", qaExcluded: qa, buyerMetrics: false, privacy: privacy(qa) }
        : decisionBase({
          accepted: true,
          isReceipt: false,
          partition: qa ? "qa" : "live",
          qaExcluded: qa,
          buyerMetrics: false,
          stage: "discovery_read",
          privacy: privacy(qa),
        });
      assertNoForbiddenPii(record);
      if (req && typeof req === "object") req.attribution = record;
      if (typeof next === "function") next();
      return record;
    } catch (error) {
      if (typeof next === "function") {
        next(error);
        return undefined;
      }
      throw error;
    }
  };
}
