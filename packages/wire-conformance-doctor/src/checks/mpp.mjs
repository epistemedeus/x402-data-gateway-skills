// SPDX-License-Identifier: MIT
// MPP challenge: HTTP 402, WWW-Authenticate Payment, exposed headers, OpenAPI offers.

function hasPaymentScheme(values) {
  return values.some((value) => /(?:^|,)\s*payment(?:\s|=|$)/i.test(value));
}

function findOffers(node, depth = 0) {
  if (!node || depth > 12) return null;
  if (Array.isArray(node)) {
    for (const item of node) {
      const found = findOffers(item, depth + 1);
      if (found) return found;
    }
    return null;
  }
  if (typeof node === "object") {
    const info = node["x-payment-info"];
    if (info && typeof info === "object" && Array.isArray(info.offers)) return info.offers;
    for (const value of Object.values(node)) {
      const found = findOffers(value, depth + 1);
      if (found) return found;
    }
  }
  return null;
}

function offersOk(offers) {
  if (!Array.isArray(offers) || offers.length === 0) return false;
  return offers.every((offer) => {
    if (!offer || typeof offer !== "object") return false;
    const amountOk = typeof offer.amount === "number" || (typeof offer.amount === "string" && offer.amount.length > 0);
    return amountOk
      && typeof offer.currency === "string" && offer.currency.length > 0
      && typeof offer.description === "string" && offer.description.length > 0
      && typeof offer.intent === "string" && offer.intent.length > 0
      && typeof offer.method === "string" && offer.method.length > 0;
  });
}

export async function checkMpp(pageUrl, ctx) {
  let origin;
  try {
    origin = new URL(pageUrl).origin;
  } catch {
    return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["invalid_url"] };
  }
  const challenge = await ctx.request(pageUrl, { method: "GET", headers: { Accept: "application/json" } });
  const openapiUrl = new URL("/openapi.json", origin);
  const spec = await ctx.request(openapiUrl, { method: "GET", headers: { Accept: "application/json" } });
  if (!challenge.ok && !spec.ok) {
    const blocked = challenge.code === "ssrf_blocked" || spec.code === "ssrf_blocked";
    return blocked
      ? { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["mpp_blocked"] }
      : { outcome: "unreachable", failureCodes: [], reasons: ["mpp_unreachable"] };
  }
  const failureCodes = [];
  const reasons = [];
  if (!challenge.ok || challenge.statusCode !== 402) {
    reasons.push("mpp_status");
    failureCodes.push("mpp_missing_payment_expose");
  } else {
    const scheme = hasPaymentScheme(ctx.headers(challenge, "www-authenticate"));
    const acao = ctx.headers(challenge, "access-control-allow-origin").some((value) => value.trim().length > 0);
    const auth = ctx.token(challenge, "access-control-expose-headers", "www-authenticate");
    const receipt = ctx.token(challenge, "access-control-expose-headers", "payment-receipt");
    if (!scheme || !acao || !auth || !receipt) {
      reasons.push("mpp_expose");
      failureCodes.push("mpp_missing_payment_expose");
    }
  }
  const doc = spec.ok ? ctx.parseJson(spec) : null;
  const version = doc && typeof doc.openapi === "string" ? doc.openapi : "";
  const offers = doc ? findOffers(doc) : null;
  if (!spec.ok || spec.statusCode !== 200 || !version.startsWith("3.1") || !offersOk(offers)) {
    reasons.push("mpp_openapi");
    failureCodes.push("mpp_missing_openapi_offers");
  }
  return {
    outcome: "http",
    failureCodes: [...new Set(failureCodes)].sort(),
    reasons,
    metrics: {
      http402: challenge.ok && challenge.statusCode === 402 ? 1 : 0,
      openapiOk: failureCodes.includes("mpp_missing_openapi_offers") ? 0 : 1,
    },
  };
}
