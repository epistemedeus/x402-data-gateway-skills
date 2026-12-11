// SPDX-License-Identifier: MIT OR CC0-1.0
// Contact: contact@neomorphic.io

import { createHash } from "node:crypto";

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

export function forbiddenKey(name) {
  return FORBIDDEN_NORM.has(normalizeForbiddenKey(name));
}

export class AnonymizeError extends Error {
  constructor(code, message) {
    super(message || code);
    this.name = "AnonymizeError";
    this.code = code;
  }
}

export function assertNoForbiddenPii(value, seen = new Set()) {
  if (value === null || typeof value !== "object") return;
  if (seen.has(value)) return;
  seen.add(value);
  if (Array.isArray(value)) {
    for (const item of value) assertNoForbiddenPii(item, seen);
    return;
  }
  for (const [key, child] of Object.entries(value)) {
    if (forbiddenKey(key)) throw new AnonymizeError("forbidden_pii", normalizeForbiddenKey(key));
    assertNoForbiddenPii(child, seen);
  }
}

export function sha256Host(hostname) {
  return createHash("sha256").update(String(hostname).trim().toLowerCase().replace(/\.$/, "")).digest("hex");
}

const IPV4 = /\b(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}\b/;
const WALLET = /\b0x[a-f0-9]{40}\b/i;
const BARE_WALLET = /^(?:0x)?[a-f0-9]{40}$/i;
const URL_TEXT = /https?:\/\//i;
const HOSTNAME = /\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}\b/i;

export function textLeakKinds(value) {
  const norm = String(value).normalize("NFKC");
  const kinds = [];
  if (norm.includes("@")) kinds.push("at");
  if (URL_TEXT.test(norm)) kinds.push("url");
  if (IPV4.test(norm)) kinds.push("ipv4");
  if (WALLET.test(norm)) kinds.push("wallet");
  if (HOSTNAME.test(norm)) kinds.push("hostname");
  if (norm.includes("\u2014")) kinds.push("em_dash");
  if (norm.includes("\u2013")) kinds.push("en_dash");
  if (norm.includes(["$", "49"].join(""))) kinds.push("price");
  return kinds;
}

export function assertAnonymized(value) {
  assertNoForbiddenPii(value);
  const leaks = new Set();
  walkStrings(value, (text) => {
    if (BARE_WALLET.test(text) && text.length !== 64) leaks.add("wallet");
    for (const kind of textLeakKinds(text)) leaks.add(kind);
  });
  const serialized = JSON.stringify(value);
  for (const kind of textLeakKinds(serialized)) leaks.add(kind);
  if (leaks.size) throw new AnonymizeError("pii_leak", [...leaks].sort().join(","));
}

function walkStrings(value, visit, seen = new Set()) {
  if (typeof value === "string") {
    visit(value);
    return;
  }
  if (value === null || typeof value !== "object") return;
  if (seen.has(value)) return;
  seen.add(value);
  if (Array.isArray(value)) {
    for (const item of value) walkStrings(item, visit, seen);
    return;
  }
  for (const child of Object.values(value)) walkStrings(child, visit, seen);
}
