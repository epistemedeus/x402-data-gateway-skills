// SPDX-License-Identifier: MIT
// Parse x402 PAYMENT-REQUIRED and Tempo MPP WWW-Authenticate: Payment challenges.

import { appendFileSync, mkdirSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

export const HEADER_BUDGET_BYTES = 6500;

const STABLE_6 = new Set([
  "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",
  "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
  "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359",
  "epjfwdd5aufqssqem2qn1xzybapc8g4weggkzwytdt1v",
]);

const RECEIPT_DROP = /signature|private|secret|mnemonic|seed|payer|authorization|password|token/i;

export function headerBytes(value) {
  return Buffer.byteLength(String(value ?? ""), "utf8");
}

export function bridgeHome(env = process.env) {
  if (env.X402_BRIDGE_HOME) return env.X402_BRIDGE_HOME;
  return join(homedir(), ".x402-mcp-bridge");
}

export function receiptPath(env = process.env) {
  return join(bridgeHome(env), "receipts.ndjson");
}

export function microsToUsdString(micros) {
  const value = typeof micros === "bigint" ? micros : BigInt(micros);
  const negative = value < 0n;
  const abs = negative ? -value : value;
  const whole = abs / 1_000_000n;
  const frac = (abs % 1_000_000n).toString().padStart(6, "0").replace(/0+$/, "");
  const body = frac ? `${whole.toString()}.${frac}` : whole.toString();
  return negative ? `-${body}` : body;
}

function isStableAsset(asset) {
  return typeof asset === "string" && STABLE_6.has(asset.toLowerCase());
}

function stableDecimals(offer, asset, currency) {
  if (Number.isInteger(offer.decimals)) return offer.decimals;
  if (offer.extra && Number.isInteger(offer.extra.decimals)) return offer.extra.decimals;
  const name = offer.extra && typeof offer.extra.name === "string" ? offer.extra.name : "";
  if (isStableAsset(asset) || name === "USD Coin" || currency === "USDC" || currency === "USD") return 6;
  return null;
}

export function amountToUsdMicros(offer) {
  if (!offer || typeof offer !== "object") return null;
  const raw = offer.amount ?? offer.maxAmountRequired ?? offer.price;
  if (raw == null) return null;
  const text = String(raw).trim();
  const asset = typeof offer.asset === "string" ? offer.asset : "";
  const currency = typeof offer.currency === "string" ? offer.currency : "";
  const decimals = stableDecimals(offer, asset || currency, currency);
  if (/^\d+$/.test(text) && decimals != null) {
    const units = BigInt(text);
    if (decimals === 6) return units;
    if (decimals < 6) return units * (10n ** BigInt(6 - decimals));
    return units / (10n ** BigInt(decimals - 6));
  }
  const priced = currency === "USD" || currency === "USDC" || currency === "usd" || decimals != null;
  if (priced && /^\d+\.\d{1,6}$/.test(text)) {
    const [whole, frac] = text.split(".");
    return BigInt(whole) * 1_000_000n + BigInt(frac.padEnd(6, "0"));
  }
  return null;
}

function decodeJsonPayload(value) {
  const trimmed = String(value).trim();
  if (trimmed.startsWith("{")) return JSON.parse(trimmed);
  const normalized = trimmed.replace(/-/g, "+").replace(/_/g, "/");
  const padded = normalized + "=".repeat((4 - (normalized.length % 4)) % 4);
  return JSON.parse(Buffer.from(padded, "base64").toString("utf8"));
}

function publicOffer(offer) {
  const micros = amountToUsdMicros(offer);
  const amount = offer.amount ?? offer.maxAmountRequired ?? offer.price ?? null;
  return {
    scheme: offer.scheme ?? null,
    network: offer.network ?? null,
    asset: offer.asset ?? (typeof offer.currency === "string" ? offer.currency : null),
    amount: amount == null ? null : String(amount),
    payTo: offer.payTo ?? offer.recipient ?? offer.payee ?? null,
    maxTimeoutSeconds: Number.isInteger(offer.maxTimeoutSeconds) ? offer.maxTimeoutSeconds : null,
    priceUsd: micros == null ? null : microsToUsdString(micros),
    priceUsdMicros: micros == null ? null : micros.toString(),
  };
}

function pickOffer(accepts) {
  if (!Array.isArray(accepts) || accepts.length === 0) return null;
  const priced = accepts.filter((item) => item && typeof item === "object" && amountToUsdMicros(item) != null);
  return priced.find((item) => item.network === "eip155:8453") || priced[0] || accepts.find((item) => item && typeof item === "object") || null;
}

function budgetGate(headerValue) {
  const bytes = headerBytes(headerValue);
  if (!headerValue || bytes === 0) return { ok: false, reason: "missing_header", bytes };
  if (bytes > HEADER_BUDGET_BYTES) {
    return { ok: false, reason: "header_budget", bytes, budget: HEADER_BUDGET_BYTES };
  }
  return null;
}

export function parseX402Required(headerValue) {
  const blocked = budgetGate(headerValue);
  if (blocked) return blocked;
  let decoded;
  try {
    decoded = decodeJsonPayload(headerValue);
  } catch {
    return { ok: false, reason: "malformed_header", bytes: headerBytes(headerValue) };
  }
  if (!decoded || typeof decoded !== "object" || Array.isArray(decoded)) {
    return { ok: false, reason: "malformed_header", bytes: headerBytes(headerValue) };
  }
  const accepts = Array.isArray(decoded.accepts) ? decoded.accepts : [];
  const offer = pickOffer(accepts);
  if (!offer) return { ok: false, reason: "no_offer", bytes: headerBytes(headerValue) };
  const resource = decoded.resource;
  const resourceUrl = typeof resource === "string"
    ? resource
    : resource && typeof resource.url === "string"
      ? resource.url
      : null;
  return {
    ok: true,
    protocol: "x402",
    bytes: headerBytes(headerValue),
    version: decoded.x402Version ?? null,
    resourceUrl,
    offer: publicOffer(offer),
    offerCount: accepts.length,
  };
}

function splitAuthCommas(value) {
  const parts = [];
  let buf = "";
  let quoted = false;
  for (let index = 0; index < value.length; index += 1) {
    const ch = value[index];
    if (ch === "\\" && quoted && index + 1 < value.length) {
      buf += ch + value[index + 1];
      index += 1;
      continue;
    }
    if (ch === '"') {
      quoted = !quoted;
      buf += ch;
      continue;
    }
    if (ch === "," && !quoted) {
      parts.push(buf);
      buf = "";
      continue;
    }
    buf += ch;
  }
  parts.push(buf);
  return parts;
}

function unquote(value) {
  const text = value.trim();
  if (text.length >= 2 && text.startsWith('"') && text.endsWith('"')) {
    return text.slice(1, -1).replace(/\\"/g, '"');
  }
  return text;
}

export function parseWwwAuthenticate(value) {
  const challenges = [];
  let current = null;
  if (typeof value !== "string" || !value.trim()) return challenges;
  for (const part of splitAuthCommas(value)) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const eq = trimmed.indexOf("=");
    if (eq === -1) {
      const scheme = trimmed.split(/\s+/)[0];
      current = { scheme, params: {} };
      challenges.push(current);
      continue;
    }
    const left = trimmed.slice(0, eq).trim();
    const right = unquote(trimmed.slice(eq + 1));
    const space = left.lastIndexOf(" ");
    if (space === -1) {
      if (current) current.params[left.toLowerCase()] = right;
      continue;
    }
    current = {
      scheme: left.slice(0, space).trim(),
      params: { [left.slice(space + 1).trim().toLowerCase()]: right },
    };
    challenges.push(current);
  }
  return challenges;
}

export function parseMppAuthenticate(headerValue) {
  const blocked = budgetGate(headerValue);
  if (blocked) return blocked;
  const challenges = parseWwwAuthenticate(headerValue).filter((item) => item.scheme.toLowerCase() === "payment");
  if (!challenges.length) return { ok: false, reason: "no_payment_scheme", bytes: headerBytes(headerValue) };
  const params = challenges[0].params;
  let requestObj = null;
  if (params.request) {
    try {
      const decoded = decodeJsonPayload(params.request);
      requestObj = decoded && typeof decoded === "object" && !Array.isArray(decoded) ? decoded : null;
    } catch {
      requestObj = null;
    }
  }
  const fromRequest = requestObj || {};
  const offer = publicOffer({
    scheme: "mpp",
    network: params.network || fromRequest.network || null,
    asset: params.asset || fromRequest.asset || null,
    currency: params.currency || fromRequest.currency || null,
    amount: params.amount || fromRequest.amount || fromRequest.maxAmountRequired || null,
    payTo: params.recipient || params.payto || params.payee || fromRequest.recipient || fromRequest.payTo || fromRequest.payee || null,
    extra: fromRequest.methodDetails,
  });
  if (!offer.amount) return { ok: false, reason: "no_offer", bytes: headerBytes(headerValue) };
  return {
    ok: true,
    protocol: "mpp",
    bytes: headerBytes(headerValue),
    version: null,
    resourceUrl: params.realm || null,
    offer,
    offerCount: challenges.length,
    method: params.method || null,
    intent: params.intent || null,
  };
}

export function parseChallenge({ paymentRequired, wwwAuthenticate } = {}) {
  if (paymentRequired) return parseX402Required(paymentRequired);
  if (wwwAuthenticate) return parseMppAuthenticate(wwwAuthenticate);
  return { ok: false, reason: "missing_header", bytes: 0 };
}

export function sanitizeReceipt(record) {
  const out = {};
  for (const [key, value] of Object.entries(record || {})) {
    if (RECEIPT_DROP.test(key)) continue;
    if (value == null) continue;
    if (typeof value === "string" && /^(?:0x)?[0-9a-fA-F]{64}$/.test(value)) continue;
    out[key] = value;
  }
  return out;
}

export function appendReceipt(record, env = process.env) {
  const clean = sanitizeReceipt({ ts: new Date().toISOString(), ...record });
  const dir = bridgeHome(env);
  mkdirSync(dir, { recursive: true });
  appendFileSync(receiptPath(env), `${JSON.stringify(clean)}\n`, { encoding: "utf8", mode: 0o600 });
  return clean;
}
