// SPDX-License-Identifier: MIT
// Opaque hashes and a fail-closed scan for the 17 forbidden identifier keys.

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

export function normalizeKey(key) {
  return String(key).toLowerCase().replace(/[_-]/g, "");
}

const FORBIDDEN = new Set(FORBIDDEN_KEYS.map((key) => normalizeKey(key)));
const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/;
const WALLET = /0x[a-fA-F0-9]{40}\b/;
const IPV4 = /\b(?:\d{1,3}\.){3}\d{1,3}\b/;

export function hashTarget(rawUrl) {
  const url = new URL(rawUrl);
  const material = `neomorphic-erc8004-wire-2026-12-11:${url.origin.toLowerCase()}${url.pathname}`;
  return createHash("sha256").update(material).digest("hex");
}

export function hashAgent(chainId, tokenId) {
  const material = `neomorphic-erc8004-agent-v1:${chainId}:${tokenId}`;
  return createHash("sha256").update(material).digest("hex");
}

export function hashText(text) {
  return createHash("sha256").update(String(text)).digest("hex");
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

function walkStrings(value, visit) {
  if (typeof value === "string") {
    visit(value);
    return;
  }
  if (Array.isArray(value)) {
    for (const item of value) walkStrings(item, visit);
    return;
  }
  if (value && typeof value === "object") {
    for (const item of Object.values(value)) walkStrings(item, visit);
  }
}

export function assertBenchmarkClean(value) {
  assertNoForbiddenKeys(value);
  walkStrings(value, (text) => {
    if (EMAIL.test(text)) throw new Error("forbidden_email_value");
    if (text.includes("@")) throw new Error("forbidden_at_value");
    if (WALLET.test(text)) throw new Error("forbidden_wallet_value");
    if (text.includes("0x") || text.includes("0X")) throw new Error("forbidden_hex_prefix");
    if (text.includes("http://") || text.includes("https://")) throw new Error("forbidden_url_value");
    if (IPV4.test(text)) throw new Error("forbidden_ip_value");
  });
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

export function stableStringify(value) {
  return `${JSON.stringify(sortValue(value), null, 2)}\n`;
}
