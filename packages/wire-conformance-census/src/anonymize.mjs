// SPDX-License-Identifier: MIT
// Opaque target hashes and a fail-closed scan for forbidden identifier keys.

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

const FORBIDDEN = new Set(FORBIDDEN_KEYS.map((key) => key.toLowerCase()));

const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/;
const WALLET = /0x[a-fA-F0-9]{40}\b/;
const URL_RE = /https?:\/\/[^\s"'\\<>)]+/g;
const IPV4 = /\b(?:\d{1,3}\.){3}\d{1,3}\b/;

export const PATCH_URL_HOSTS = new Set([
  "example.invalid",
  "static.modelcontextprotocol.io",
]);

export function hashTarget(rawUrl) {
  const url = new URL(rawUrl);
  const material = `neomorphic-census-2026-12-11:${url.origin}${url.pathname}`;
  return createHash("sha256").update(material).digest("hex").slice(0, 16);
}

export function assertNoForbiddenKeys(value, path = "$") {
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertNoForbiddenKeys(item, `${path}[${index}]`));
    return;
  }
  if (!value || typeof value !== "object") return;
  for (const key of Object.keys(value)) {
    if (FORBIDDEN.has(key.toLowerCase())) {
      throw new Error(`forbidden_key ${key} at ${path}`);
    }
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

export function assertNoSensitiveValues(value, mode) {
  assertNoForbiddenKeys(value);
  walkStrings(value, (text) => {
    if (EMAIL.test(text)) throw new Error("forbidden_email_value");
    if (WALLET.test(text)) throw new Error("forbidden_wallet_value");
    if (mode === "census") {
      if (text.includes("http://") || text.includes("https://")) throw new Error("forbidden_url_value");
      if (IPV4.test(text)) throw new Error("forbidden_ip_value");
      if (text.includes("@")) throw new Error("forbidden_at_value");
    }
    if (mode === "patches") {
      const found = text.match(URL_RE) || [];
      for (const item of found) {
        let host = "";
        try {
          host = new URL(item).hostname;
        } catch {
          throw new Error("forbidden_url_value");
        }
        if (!PATCH_URL_HOSTS.has(host)) throw new Error(`unexpected_patch_host ${host}`);
      }
    }
  });
}

export function stableStringify(value) {
  return `${JSON.stringify(sortValue(value), null, 2)}\n`;
}

function sortValue(value) {
  if (Array.isArray(value)) return value.map(sortValue);
  if (!value || typeof value !== "object") return value;
  const out = {};
  for (const key of Object.keys(value).sort()) out[key] = sortValue(value[key]);
  return out;
}
