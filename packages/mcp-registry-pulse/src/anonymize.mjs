// SPDX-License-Identifier: MIT
// Opaque host hashes and a fail-closed scan for the 17 forbidden identifier keys.

import { createHash } from "node:crypto";

export const FORBIDDEN_KEYS = [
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
];

const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/;
const HOSTNAME = /(?:^|[^A-Za-z0-9_-])(?:[A-Za-z0-9-]{1,63}\.)+(?:[A-Za-z]{2,63})(?:[^A-Za-z0-9_-]|$)/;
const IPV4 = /\b(?:\d{1,3}\.){3}\d{1,3}\b/;
const HEX40 = /(?:^|[^0-9A-Fa-f])[0-9A-Fa-f]{40}(?:[^0-9A-Fa-f]|$)/;

export function normalizeKey(key) {
  return String(key).toLowerCase().replace(/[_-]/g, "");
}

const FORBIDDEN = new Set(FORBIDDEN_KEYS.map((key) => normalizeKey(key)));

export function hashHost(origin) {
  const material = `neomorphic-mcp-registry-pulse-2026-12-11:${String(origin).toLowerCase()}`;
  return createHash("sha256").update(material).digest("hex");
}

export function hashCard(rawUrl) {
  const url = new URL(rawUrl);
  url.search = "";
  url.hash = "";
  url.username = "";
  url.password = "";
  const material = `neomorphic-mcp-registry-pulse-a2a-2026-12-11:${url.origin}${url.pathname}`;
  return createHash("sha256").update(material).digest("hex");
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

function walk(value, visit) {
  if (typeof value === "string") {
    visit(value);
    return;
  }
  if (Array.isArray(value)) {
    for (const item of value) walk(item, visit);
    return;
  }
  if (value && typeof value === "object") {
    for (const [key, item] of Object.entries(value)) {
      visit(String(key));
      walk(item, visit);
    }
  }
}

export function assertPulseClean(value) {
  assertNoForbiddenKeys(value);
  walk(value, (text) => {
    const norm = text.normalize("NFKC");
    if (norm.includes("@")) throw new Error("forbidden_at_value");
    if (EMAIL.test(norm)) throw new Error("forbidden_email_value");
    if (norm.toLowerCase().includes("0x")) throw new Error("forbidden_hex_prefix");
    if (HEX40.test(norm)) throw new Error("forbidden_wallet_value");
    if (/https?:\/\//i.test(norm)) throw new Error("forbidden_url_value");
    if (IPV4.test(norm)) throw new Error("forbidden_ip_value");
    if (HOSTNAME.test(norm)) throw new Error("forbidden_hostname_value");
  });
}

export function sortValue(value) {
  if (Array.isArray(value)) return value.map(sortValue);
  if (!value || typeof value !== "object") return value;
  const out = {};
  for (const key of Object.keys(value).sort()) out[key] = sortValue(value[key]);
  return out;
}

export function stableStringify(value) {
  return `${JSON.stringify(sortValue(value), null, 2)}\n`;
}
