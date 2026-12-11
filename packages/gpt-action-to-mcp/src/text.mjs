import { createHash } from "node:crypto";

export const PACKAGE_VERSION = "0.1.0";

export const EM_DASH = String.fromCharCode(0x2014);
export const EN_DASH = String.fromCharCode(0x2013);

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

const FORBIDDEN = new Set(FORBIDDEN_KEYS.map((key) => key.toLowerCase()));

export function sha256(value) {
  const data = Buffer.isBuffer(value) ? value : Buffer.from(String(value));
  return createHash("sha256").update(data).digest("hex");
}

export function cleanText(value, max = 300) {
  if (typeof value !== "string") return "";
  let text = value.replaceAll(EM_DASH, "-").replaceAll(EN_DASH, "-");
  text = text.replace(/[\u0000-\u001f\u007f]/g, " ");
  text = text.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, "[redacted]");
  text = text.replace(/\s+/g, " ").trim();
  if (max > 0 && text.length > max) text = text.slice(0, max).trim();
  return text;
}

export function sortKeys(value) {
  if (Array.isArray(value)) return value.map(sortKeys);
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value).sort()) out[key] = sortKeys(value[key]);
    return out;
  }
  return value;
}

export function canonicalJson(value) {
  return `${JSON.stringify(sortKeys(value), null, 2)}\n`;
}

export function forbiddenKeys(value, found = []) {
  if (Array.isArray(value)) {
    for (const item of value) forbiddenKeys(item, found);
    return found;
  }
  if (value && typeof value === "object") {
    for (const key of Object.keys(value)) {
      if (FORBIDDEN.has(key.toLowerCase())) found.push(key);
      forbiddenKeys(value[key], found);
    }
  }
  return found;
}

export function asciiLabel(value, max, fallback) {
  const text = cleanText(value, max).replace(/[^\x20-\x7e]/g, "").trim();
  if (!text) return fallback;
  return text.slice(0, max);
}
