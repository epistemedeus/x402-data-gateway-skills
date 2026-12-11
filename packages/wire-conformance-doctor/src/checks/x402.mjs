// SPDX-License-Identifier: MIT
// HTTP 402 payment-required budget, bazaar extension, and CORS exposure.

export const VALUE_PASS_MAX = 6500;
export const VALUE_OVERFLOW = 8192;
export const HEADER_BLOCK_MAX = 8192;

function decodePayment(value) {
  const text = String(value || "").trim();
  if (!text) return null;
  const parse = (raw) => {
    try {
      const parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
      return parsed;
    } catch {
      return null;
    }
  };
  if (text.startsWith("{")) return parse(text);
  const compact = text.replace(/-/g, "+").replace(/_/g, "/");
  const pad = compact.length % 4 === 0 ? compact : compact + "=".repeat(4 - (compact.length % 4));
  if (!/^[A-Za-z0-9+/]+={0,2}$/.test(pad)) return null;
  const decoded = Buffer.from(pad, "base64").toString("utf8");
  if (!decoded || decoded.includes("\uFFFD")) return null;
  return parse(decoded);
}

function paymentValue(ctx, res) {
  let chosen = "";
  let size = -1;
  for (const value of ctx.headers(res, "payment-required")) {
    const bytes = Buffer.byteLength(value);
    if (bytes > size) {
      chosen = value;
      size = bytes;
    }
  }
  return { present: size >= 0, value: chosen, bytes: size };
}

function codesFor(ctx, res) {
  const codes = [];
  if (!res.ok) return { codes: [], transport: res.code === "ssrf_blocked" ? "blocked" : "unreachable" };
  if (res.statusCode !== 402) codes.push("x402_not_402");
  const payment = paymentValue(ctx, res);
  const block = ctx.blockBytes(res);
  if (payment.present) {
    if (payment.bytes > VALUE_OVERFLOW || block > HEADER_BLOCK_MAX) codes.push("x402_header_overflow_8192");
    else if (payment.bytes > VALUE_PASS_MAX) codes.push("x402_header_over_6500");
  }
  const decoded = payment.present ? decodePayment(payment.value) : null;
  if (res.statusCode === 402 && payment.present && !decoded) codes.push("x402_invalid_payment_required");
  const acao = ctx.headers(res, "access-control-allow-origin").some((value) => value.trim().length > 0);
  const exposed = ctx.token(res, "access-control-expose-headers", "payment-required");
  if (res.statusCode === 402 && (!acao || !exposed)) codes.push("cors_missing_payment_required");
  const bazaar = Boolean(decoded && decoded.extensions && Object.prototype.hasOwnProperty.call(decoded.extensions, "bazaar") && decoded.extensions.bazaar && typeof decoded.extensions.bazaar === "object");
  if (res.statusCode === 402 && decoded && !bazaar) codes.push("x402_missing_bazaar_extension");
  return {
    codes,
    transport: "http",
    metrics: {
      http402: res.statusCode === 402 ? 1 : 0,
      valueBytes: payment.present ? payment.bytes : -1,
      headerBlockBytes: block,
      bazaar: bazaar ? 1 : 0,
      expose: exposed ? 1 : 0,
    },
  };
}

export async function checkX402(pageUrl, ctx) {
  const headers = { Accept: "application/json" };
  const get = await ctx.request(pageUrl, { method: "GET", headers });
  const head = await ctx.request(pageUrl, { method: "HEAD", headers });
  const parts = [codesFor(ctx, get), codesFor(ctx, head)];
  if (parts.every((part) => part.transport === "blocked")) {
    return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["x402_blocked"] };
  }
  if (parts.every((part) => part.transport === "unreachable")) {
    return { outcome: "unreachable", failureCodes: [], reasons: ["x402_unreachable"] };
  }
  const failureCodes = [...new Set(parts.flatMap((part) => part.codes))].sort();
  const reasons = [];
  if (!get.ok) reasons.push("get_transport");
  if (!head.ok) reasons.push("head_transport");
  return {
    outcome: "http",
    failureCodes,
    reasons,
    metrics: parts[0].metrics || {},
  };
}
