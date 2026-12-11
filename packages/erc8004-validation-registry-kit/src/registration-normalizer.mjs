// SPDX-License-Identifier: MIT OR CC0-1.0
// Normalize ERC-8004 registration-v1 documents without minting or deleting registrations.

import { createHash } from "node:crypto";
import { assertNoBidi } from "./taxonomy.mjs";

export const REGISTRATION_TYPE = "https://eips.ethereum.org/EIPS/eip-8004#registration-v1";

export const FORBIDDEN_KEYS = Object.freeze([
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

const FORBIDDEN = new Set(FORBIDDEN_KEYS.map((key) => normalizeKey(key)));
const SERVICE_CANON = new Map([
  ["web", "web"],
  ["mcp", "MCP"],
  ["a2a", "A2A"],
  ["oasf", "OASF"],
]);
const ADDRESS = /0x[a-fA-F0-9]{40}/g;
const REGISTRY = /^[A-Za-z][A-Za-z0-9]*:\d+:0x[a-fA-F0-9]{40}$/;
const UINT = /^(0|[1-9][0-9]*)$/;

export function normalizeKey(key) {
  return String(key).toLowerCase().replace(/[_-]/g, "");
}

export function assertNoForbiddenKeys(value, path = "$") {
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertNoForbiddenKeys(item, `${path}[${index}]`));
    return;
  }
  if (!value || typeof value !== "object") return;
  for (const key of Object.keys(value)) {
    if (FORBIDDEN.has(normalizeKey(key))) throw new Error(`forbidden_key ${key} at ${path}`);
    assertNoForbiddenKeys(value[key], `${path}.${key}`);
  }
}

export function assertNoSecrets(value, path = "$") {
  if (typeof value === "string") {
    if (value.includes("BEGIN PRIVATE KEY") || value.includes("BEGIN EC PRIVATE KEY")) {
      throw new Error(`forbidden_secret ${path}`);
    }
    return;
  }
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertNoSecrets(item, `${path}[${index}]`));
    return;
  }
  if (!value || typeof value !== "object") return;
  for (const key of Object.keys(value)) {
    const normalized = normalizeKey(key);
    if (normalized.includes("privatekey") || normalized === "mnemonic" || normalized.includes("seedphrase")) {
      throw new Error(`forbidden_secret ${key} at ${path}`);
    }
    assertNoSecrets(value[key], `${path}.${key}`);
  }
}

export function cloneJson(value) {
  return JSON.parse(JSON.stringify(value));
}

export function sortValue(value) {
  if (Array.isArray(value)) return value.map(sortValue);
  if (!value || typeof value !== "object") return value;
  const out = {};
  for (const key of Object.keys(value).sort()) out[key] = sortValue(value[key]);
  return out;
}

export function canonicalJson(value) {
  return JSON.stringify(sortValue(value));
}

function isAgentId(value) {
  if (typeof value === "number") return Number.isSafeInteger(value) && value >= 0;
  if (typeof value !== "string" || !UINT.test(value)) return false;
  const parsed = BigInt(value);
  return parsed >= 0n && parsed < (1n << 256n);
}

function isValidRegistration(entry) {
  if (!entry || typeof entry !== "object" || Array.isArray(entry)) return false;
  if (!Object.prototype.hasOwnProperty.call(entry, "agentId")) return false;
  if (!Object.prototype.hasOwnProperty.call(entry, "agentRegistry")) return false;
  if (!isAgentId(entry.agentId)) return false;
  return typeof entry.agentRegistry === "string" && REGISTRY.test(entry.agentRegistry);
}

function canonicalServiceName(name) {
  const mapped = SERVICE_CANON.get(name.toLowerCase());
  return mapped || name;
}

function canonicalOasfVersion(version) {
  const stripped = version.replace(/^[vV]/, "");
  if (/^\d+\.\d+\.\d+$/.test(stripped)) return stripped;
  return version;
}

function normalizeService(service) {
  if (!service || typeof service !== "object" || Array.isArray(service)) throw new Error("bad_service");
  if (typeof service.name !== "string" || service.name.length === 0) throw new Error("bad_service");
  if (typeof service.endpoint !== "string" || service.endpoint.length === 0) throw new Error("bad_service");
  const copy = cloneJson(service);
  copy.name = canonicalServiceName(copy.name);
  if (copy.name === "OASF" && typeof copy.version === "string") {
    copy.version = canonicalOasfVersion(copy.version);
  }
  return copy;
}

function walletToken(address) {
  const digest = createHash("sha256").update(`erc8004-agent-wallet:${address.toLowerCase()}`).digest("hex");
  return `redacted:${digest}`;
}

function rememberAddresses(text, found) {
  const matches = text.match(ADDRESS) || [];
  for (const match of matches) found.add(match.toLowerCase());
}

function redactString(text, found) {
  rememberAddresses(text, found);
  return text.replace(ADDRESS, (match) => walletToken(match));
}

function redactInPlace(value, found) {
  if (Array.isArray(value)) {
    for (const item of value) redactInPlace(item, found);
    return;
  }
  if (!value || typeof value !== "object") return;
  const metaKey = typeof value.metadataKey === "string" ? value.metadataKey : "";
  const metaIsWallet = normalizeKey(metaKey) === "agentwallet";
  if (metaIsWallet && typeof value.metadataValue === "string") {
    value.metadataValue = redactString(value.metadataValue, found);
  }
  for (const key of Object.keys(value)) {
    if (metaIsWallet && key === "metadataValue") continue;
    if (normalizeKey(key) === "agentwallet" && typeof value[key] === "string") {
      value[key] = redactString(value[key], found);
    } else {
      redactInPlace(value[key], found);
    }
  }
}

function sweep(value, found) {
  if (typeof value === "string") {
    return value.replace(ADDRESS, (match) => (found.has(match.toLowerCase()) ? walletToken(match) : match));
  }
  if (Array.isArray(value)) return value.map((item) => sweep(item, found));
  if (!value || typeof value !== "object") return value;
  const out = {};
  for (const key of Object.keys(value)) out[key] = sweep(value[key], found);
  return out;
}

function anonymizeBody(body, registrations) {
  const copy = cloneJson(body);
  delete copy.registrations;
  const found = new Set();
  redactInPlace(copy, found);
  const swept = sweep(copy, found);
  if (registrations) swept.registrations = registrations.map((entry) => cloneJson(entry));
  return swept;
}

function buildBody(input, services, registrations) {
  const body = {};
  for (const key of Object.keys(input)) {
    if (key === "services") body.services = services;
    else if (key === "registrations") body.registrations = registrations.map((entry) => cloneJson(entry));
    else body[key] = cloneJson(input[key]);
  }
  body.type = REGISTRATION_TYPE;
  if (!Object.prototype.hasOwnProperty.call(body, "services")) body.services = services;
  return body;
}

export function normalizeRegistration(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("bad_registration");
  assertNoForbiddenKeys(input);
  assertNoSecrets(input);
  assertNoBidi(input);
  if (input.type !== REGISTRATION_TYPE) throw new Error("bad_registration_type");
  if (typeof input.name !== "string" || input.name.length === 0 || input.name.length > 500) {
    throw new Error("bad_name");
  }
  if (!Array.isArray(input.services)) throw new Error("bad_services");
  const services = input.services.map(normalizeService);
  let registrations;
  if (Object.prototype.hasOwnProperty.call(input, "registrations")) {
    if (!Array.isArray(input.registrations)) throw new Error("bad_registrations");
    registrations = input.registrations.map((entry) => {
      if (!isValidRegistration(entry)) throw new Error("invalid_registration");
      return cloneJson(entry);
    });
  }
  const normalized = buildBody(input, services, registrations);
  const anonymized = anonymizeBody(normalized, registrations);
  return {
    schema: "neomorphic.erc8004.normalized-registration.v1",
    registrationsPreserved: true,
    registrationCount: registrations ? registrations.length : 0,
    normalized,
    anonymized,
  };
}
