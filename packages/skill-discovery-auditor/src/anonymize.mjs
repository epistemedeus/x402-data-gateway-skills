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

const AT = String.fromCharCode(64);
const EM = String.fromCharCode(0x2014);
const EN = String.fromCharCode(0x2013);
const PRICE_RE = new RegExp("\\$" + "49(?!\\d)");
const EMAIL_RE = new RegExp("[A-Za-z0-9._%+-]+" + AT + "[A-Za-z0-9.-]+\\.[A-Za-z]{2,}", "g");
const CONTACT = "contact" + AT + "neomorphic.io";
const SCOPE = AT + "neomorphic/";

const FORBIDDEN_NORMALIZED = new Map(
  FORBIDDEN_PII_KEYS.map((key) => [normalizeKey(key), key]),
);

const CODENAME_RES = [
  ["Pil", "ot"],
  ["pil", "ot"],
  ["Plan", " 35"],
  ["Move", " 37"],
  ["Gro", "k"],
  ["gro", "k"],
  ["Ne", "on"],
  ["ne", "on"],
  ["S", "ol"],
  ["Op", "us"],
  ["op", "us"],
  ["Hyr", "os"],
  ["hyr", "os"],
].map((parts) => new RegExp("\\b" + parts.join("") + "\\b"));

CODENAME_RES.push(
  new RegExp("\\bH15-" + "BEE\\b"),
  new RegExp("\\bN-" + "LAB-\\d+\\b"),
  new RegExp("\\bN-" + "BTY-\\d+\\b"),
  new RegExp("\\bAlp" + "ha " + "(?:de" + "sk|hu" + "nt|ro" + "und)\\b"),
  new RegExp("\\bowner " + "QA\\b"),
  new RegExp("\\bprivate " + "controller\\b"),
);

const COMPETITOR_RES = [
  ["Stripe", " Atlas"],
  ["Legal", "Zoom"],
  ["First", "base"],
  ["Cler", "ky"],
  ["Zen", "Business"],
  ["Doo", "la"],
  ["Payo", "neer"],
  ["Northwest", " Registered Agent"],
].map((parts) => new RegExp(parts.join(""), "i"));

function secretNeedles() {
  return [
    "-----BEGIN " + "PRIVATE KEY-----",
    "-----BEGIN " + "OPENSSH PRIVATE KEY-----",
    "-----BEGIN " + "RSA PRIVATE KEY-----",
    "-----BEGIN " + "EC PRIVATE KEY-----",
    "sk_" + "live_",
    "sk_" + "test_",
  ];
}

export function normalizeKey(key) {
  return String(key).toLowerCase().replace(/[_-]/g, "");
}

export function collectForbiddenKeys(value, found = new Set()) {
  if (Array.isArray(value)) {
    for (const item of value) collectForbiddenKeys(item, found);
    return [...found].sort();
  }
  if (!value || typeof value !== "object") return [...found].sort();
  for (const key of Object.keys(value)) {
    const canonical = FORBIDDEN_NORMALIZED.get(normalizeKey(key));
    if (canonical) found.add(canonical);
    collectForbiddenKeys(value[key], found);
  }
  return [...found].sort();
}

export function hasBidiOrControl(text) {
  for (const char of text) {
    const code = char.codePointAt(0);
    if (
      (code >= 0x202a && code <= 0x202e) ||
      (code >= 0x2066 && code <= 0x2069) ||
      (code >= 0x200b && code <= 0x200f) ||
      code === 0xfeff
    ) {
      return true;
    }
    if ((code < 32 && code !== 9 && code !== 10 && code !== 13) || code === 127) {
      return true;
    }
  }
  return false;
}

export function hasIpv4(text) {
  const re = /\b(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\b/g;
  for (const match of text.matchAll(re)) {
    if (match.slice(1, 5).every((part) => Number(part) <= 255)) return true;
  }
  return false;
}

export function hasWallet(text) {
  return /0x[a-fA-F0-9]{40}(?![a-fA-F0-9])/.test(text);
}

export function hasSecret(text) {
  return secretNeedles().some((needle) => text.includes(needle));
}

export function textFindings(text) {
  const nfkc = String(text).normalize("NFKC");
  const codes = [];
  if (hasBidiOrControl(nfkc)) codes.push("bidi_or_control");
  if (nfkc.includes(EM)) codes.push("em_dash");
  if (nfkc.includes(EN)) codes.push("en_dash");
  if (PRICE_RE.test(nfkc)) codes.push("price_token");
  if (EMAIL_RE.test(nfkc)) codes.push("email");
  EMAIL_RE.lastIndex = 0;
  if (hasIpv4(nfkc)) codes.push("ipv4");
  if (hasWallet(nfkc)) codes.push("wallet");
  if (hasSecret(nfkc)) codes.push("secret");
  return codes;
}

export function publicCopyFindings(text, { allowContact = false } = {}) {
  let nfkc = String(text).normalize("NFKC");
  if (allowContact) nfkc = nfkc.split(CONTACT).join("");
  nfkc = nfkc.split(SCOPE).join("");
  const codes = new Set(textFindings(nfkc));
  if (nfkc.includes(AT)) codes.add("at");
  for (const re of CODENAME_RES) {
    if (re.test(nfkc)) codes.add("codename");
  }
  for (const re of COMPETITOR_RES) {
    if (re.test(nfkc)) codes.add("competitor");
  }
  return [...codes].sort();
}

export function canonicalJson(value) {
  return JSON.stringify(sortValue(value), null, 2) + "\n";
}

function sortValue(value) {
  if (Array.isArray(value)) return value.map(sortValue);
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value).sort()) out[key] = sortValue(value[key]);
    return out;
  }
  return value;
}

export function assertPublicRecord(value) {
  const problems = [];
  const forbidden = collectForbiddenKeys(value);
  for (const key of forbidden) problems.push({ path: "$", code: "forbidden_pii:" + key });
  const serialized = canonicalJson(value);
  for (const code of publicCopyFindings(serialized, { allowContact: false })) {
    problems.push({ path: "$", code });
  }
  if (problems.length) {
    const error = new Error(
      "public record rejected: " + problems.map((item) => item.code).join(", "),
    );
    error.problems = problems;
    throw error;
  }
  return serialized;
}

export function sha256Hex(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}
