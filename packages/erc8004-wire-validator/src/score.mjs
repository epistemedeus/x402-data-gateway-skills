// SPDX-License-Identifier: MIT
// Deterministic 0..100 wire score for registration-v1, SEP-2127, MCP, x402, MPP, and A2A.

export const REGISTRATION_TYPE = "https://eips.ethereum.org/EIPS/eip-8004#registration-v1";
export const CATALOG_VERSION = "0.9";

export const CHECKS = [
  { id: "registration.type", protocol: "registration", max: 8 },
  { id: "registration.name", protocol: "registration", max: 4 },
  { id: "registration.services", protocol: "registration", max: 4 },
  { id: "registration.registrations", protocol: "registration", max: 4 },
  { id: "sep2127.catalog", protocol: "sep2127", max: 4 },
  { id: "sep2127.spec_version", protocol: "sep2127", max: 6 },
  { id: "sep2127.host", protocol: "sep2127", max: 4 },
  { id: "sep2127.entries", protocol: "sep2127", max: 6 },
  { id: "mcp.server_card", protocol: "mcp", max: 6 },
  { id: "mcp.no_spec_version", protocol: "mcp", max: 6 },
  { id: "mcp.readonly_hint", protocol: "mcp", max: 8 },
  { id: "x402.budget", protocol: "x402", max: 8 },
  { id: "x402.bazaar", protocol: "x402", max: 6 },
  { id: "x402.cors", protocol: "x402", max: 6 },
  { id: "mpp.challenge", protocol: "mpp", max: 6 },
  { id: "mpp.cors", protocol: "mpp", max: 4 },
  { id: "a2a.card", protocol: "a2a", max: 6 },
  { id: "a2a.transport", protocol: "a2a", max: 4 },
];

export const PROTOCOL_MAX = {
  registration: 20,
  sep2127: 20,
  mcp: 20,
  x402: 20,
  mpp: 10,
  a2a: 10,
};

const FAILURE = {
  "registration.type": "registration_type",
  "registration.name": "registration_name",
  "registration.services": "registration_services",
  "registration.registrations": "registration_registrations",
  "sep2127.catalog": "sep2127_missing_ai_catalog",
  "sep2127.spec_version": "sep2127_spec_version",
  "sep2127.host": "sep2127_host",
  "sep2127.entries": "sep2127_entries",
  "mcp.server_card": "sep2127_missing_canonical_server_card",
  "mcp.no_spec_version": "server_card_spec_version",
  "x402.bazaar": "x402_missing_bazaar_extension",
  "x402.cors": "cors_missing_payment_required",
  "mpp.challenge": "mpp_missing_challenge",
  "mpp.cors": "mpp_missing_expose",
  "a2a.card": "a2a_invalid_or_missing_card",
  "a2a.transport": "a2a_transport",
};

function isObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function nonEmpty(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function registrationFlags(doc) {
  if (!isObject(doc)) {
    return { type: false, name: false, services: false, registrations: false };
  }
  const services = Array.isArray(doc.services) && doc.services.length > 0 && doc.services.every((service) => (
    isObject(service) && nonEmpty(service.name) && nonEmpty(service.endpoint)
  ));
  const registrations = Array.isArray(doc.registrations) && doc.registrations.every((entry) => (
    isObject(entry)
    && (nonEmpty(entry.agentId) || Number.isInteger(entry.agentId))
    && nonEmpty(entry.agentRegistry)
  ));
  return {
    type: doc.type === REGISTRATION_TYPE,
    name: nonEmpty(doc.name),
    services,
    registrations,
  };
}

function entryOk(entry) {
  if (!isObject(entry) || !nonEmpty(entry.identifier) || !nonEmpty(entry.type)) return false;
  const hasUrl = nonEmpty(entry.url);
  const hasData = Object.prototype.hasOwnProperty.call(entry, "data") && entry.data != null;
  return hasUrl !== hasData;
}

function catalogFlags(doc) {
  if (!isObject(doc)) return { present: false, spec: false, host: false, entries: false };
  let host = true;
  if (doc.host !== undefined) {
    host = isObject(doc.host) && nonEmpty(doc.host.displayName);
  }
  const entries = Array.isArray(doc.entries) && doc.entries.length > 0 && doc.entries.every(entryOk);
  return {
    present: true,
    spec: doc.specVersion === CATALOG_VERSION,
    host,
    entries,
  };
}

function transportOk(card, allowLoopback) {
  if (!isObject(card)) return false;
  const candidates = [];
  if (typeof card.url === "string") candidates.push(card.url);
  if (Array.isArray(card.supportedInterfaces)) {
    for (const item of card.supportedInterfaces) {
      if (typeof item === "string") candidates.push(item);
      else if (isObject(item) && typeof item.url === "string") candidates.push(item.url);
    }
  }
  if (candidates.length === 0) return false;
  return candidates.every((value) => allowedTransport(value, allowLoopback));
}

function allowedTransport(value, allowLoopback) {
  let url;
  try {
    url = new URL(value);
  } catch {
    return false;
  }
  if (url.protocol === "https:") return true;
  if (!allowLoopback || url.protocol !== "http:") return false;
  const host = url.hostname.toLowerCase();
  return host === "127.0.0.1" || host === "::1";
}

function cardOk(card) {
  if (!isObject(card) || !nonEmpty(card.name) || !Array.isArray(card.skills) || card.skills.length === 0) {
    return false;
  }
  const hasUrl = nonEmpty(card.url);
  const hasInterfaces = Array.isArray(card.supportedInterfaces) && card.supportedInterfaces.length > 0;
  return hasUrl || hasInterfaces;
}

function hintState(tools) {
  if (!Array.isArray(tools) || tools.length === 0) return "missing";
  let missing = false;
  let negative = false;
  for (const tool of tools) {
    const hint = isObject(tool) && isObject(tool.annotations) && "readOnlyHint" in tool.annotations
      ? tool.annotations.readOnlyHint
      : tool && tool.readOnlyHint;
    if (typeof hint !== "boolean") missing = true;
    else if (hint !== true) negative = true;
  }
  if (missing) return "missing";
  if (negative) return "false";
  return "pass";
}

function budgetState(x402) {
  if (!x402 || typeof x402.paymentRequiredBytes !== "number") return "missing";
  if (x402.paymentRequiredBytes > 8192) return "overflow";
  if (x402.paymentRequiredBytes > 6500) return "over";
  return "pass";
}

export function scoreObservations(obs) {
  const registration = registrationFlags(obs.registration);
  const catalog = catalogFlags(obs.catalog);
  const serverCard = isObject(obs.serverCard);
  const hints = hintState(obs.tools);
  const budget = budgetState(obs.x402);
  const a2aCard = cardOk(obs.a2a);
  const earnedById = {
    "registration.type": registration.type ? 8 : 0,
    "registration.name": registration.name ? 4 : 0,
    "registration.services": registration.services ? 4 : 0,
    "registration.registrations": registration.registrations ? 4 : 0,
    "sep2127.catalog": catalog.present ? 4 : 0,
    "sep2127.spec_version": catalog.present && catalog.spec ? 6 : 0,
    "sep2127.host": catalog.present && catalog.host ? 4 : 0,
    "sep2127.entries": catalog.present && catalog.entries ? 6 : 0,
    "mcp.server_card": serverCard ? 6 : 0,
    "mcp.no_spec_version": serverCard && !Object.prototype.hasOwnProperty.call(obs.serverCard, "specVersion") ? 6 : 0,
    "mcp.readonly_hint": hints === "pass" ? 8 : 0,
    "x402.budget": budget === "pass" ? 8 : 0,
    "x402.bazaar": obs.x402 && obs.x402.bazaar === true ? 6 : 0,
    "x402.cors": obs.x402 && obs.x402.allowOrigin === true && obs.x402.exposePayment === true ? 6 : 0,
    "mpp.challenge": obs.mpp && (obs.mpp.paymentScheme === true || obs.mpp.receiptRequired === true) ? 6 : 0,
    "mpp.cors": obs.mpp && obs.mpp.exposeAuthenticate === true ? 4 : 0,
    "a2a.card": a2aCard ? 6 : 0,
    "a2a.transport": a2aCard && transportOk(obs.a2a, obs.allowLoopback === true) ? 4 : 0,
  };
  const checks = CHECKS.map((check) => {
    const earned = earnedById[check.id];
    return { id: check.id, max: check.max, earned, pass: earned === check.max };
  });
  const failure = [];
  for (const check of checks) {
    if (check.pass) continue;
    if (!catalog.present && check.id.startsWith("sep2127.") && check.id !== "sep2127.catalog") continue;
    if (!serverCard && check.id === "mcp.no_spec_version") continue;
    if (check.id === "mcp.readonly_hint") {
      failure.push(hints === "false" ? "mcp_readonly_hint_false" : "mcp_missing_readonly_hint");
      continue;
    }
    if (check.id === "x402.budget") {
      if (budget === "overflow") failure.push("x402_header_overflow_8192");
      else if (budget === "over") failure.push("x402_header_over_6500");
      else failure.push("x402_missing_payment_required");
      continue;
    }
    failure.push(FAILURE[check.id]);
  }
  if (obs.redirectRejected) failure.push("redirect_rejected");
  const protocols = {
    registration: 0,
    sep2127: 0,
    mcp: 0,
    x402: 0,
    mpp: 0,
    a2a: 0,
  };
  for (const check of checks) {
    const protocol = CHECKS.find((item) => item.id === check.id).protocol;
    protocols[protocol] += check.earned;
  }
  const score = checks.reduce((sum, check) => sum + check.earned, 0);
  return {
    score,
    checks,
    earned: checks.map((check) => check.earned),
    failure_codes: [...new Set(failure)].sort(),
    protocols,
  };
}

export function emptyProtocols() {
  return {
    registration: 0,
    sep2127: 0,
    mcp: 0,
    x402: 0,
    mpp: 0,
    a2a: 0,
  };
}
