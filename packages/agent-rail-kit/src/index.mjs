// Agent rail: discovery, x402, MPP, and attribution. The Node HTTP server is a subpath export.

import {
  AttributionError,
  FORBIDDEN_PII_KEYS,
  PRIVATE_JWK_FIELDS,
  STRIPE_METADATA_KEYS,
  acceptStripeSettlement,
  applyStripeCheckoutAttribution,
  assertNoForbiddenPii,
  canonicalSettlementId,
  canonicalTxHash,
  classifyQuote,
  classifyX402Settlement,
  createAttributionMiddleware,
  createLedger,
  ed25519JwkThumbprint,
  fetchSignatureDirectory,
  isPilotQa,
  isQaRequest,
  normalizeSettlementRefs,
  parseSignatureAgent,
  readDirectoryJwks,
  stripeDualMetadata,
} from "./attribution.mjs";
import { RailConfigError, buildDiscoveryDocuments } from "./discovery.mjs";
import { keccak256, keccak256Hex, keccak256Prefixed } from "./keccak256.mjs";
import { buildOpenApiDocument } from "./mpp-offers.mjs";
import { quotedSha256Etag } from "./sha256.mjs";
import {
  EXPOSE_HEADERS,
  HTTP1_BLOCK_LIMIT,
  PAYMENT_VALUE_LIMIT,
  RailBudgetError,
  STOCK_CHALLENGE,
  buildX402Challenge,
  estimateHttp1Block,
  unpaidQuoteBody,
} from "./x402-quote.mjs";

export {
  AttributionError,
  EXPOSE_HEADERS,
  FORBIDDEN_PII_KEYS,
  HTTP1_BLOCK_LIMIT,
  PAYMENT_VALUE_LIMIT,
  PRIVATE_JWK_FIELDS,
  RailBudgetError,
  RailConfigError,
  STOCK_CHALLENGE,
  STRIPE_METADATA_KEYS,
  acceptStripeSettlement,
  applyStripeCheckoutAttribution,
  assertNoForbiddenPii,
  buildX402Challenge,
  canonicalSettlementId,
  canonicalTxHash,
  classifyQuote,
  classifyX402Settlement,
  createAttributionMiddleware,
  createLedger,
  ed25519JwkThumbprint,
  estimateHttp1Block,
  fetchSignatureDirectory,
  isPilotQa,
  isQaRequest,
  keccak256,
  normalizeSettlementRefs,
  keccak256Hex,
  keccak256Prefixed,
  parseSignatureAgent,
  readDirectoryJwks,
  stripeDualMetadata,
  unpaidQuoteBody,
};

const encoder = new TextEncoder();

function proofOf(body) {
  const bytes = encoder.encode(body);
  return {
    etag: quotedSha256Etag(bytes),
    hash: keccak256Prefixed(bytes),
    length: String(bytes.length),
  };
}

function baseHeaders(extra) {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    "Access-Control-Allow-Headers": "Accept, Content-Type, If-None-Match",
    "Access-Control-Expose-Headers": EXPOSE_HEADERS,
    "X-Content-Type-Options": "nosniff",
    ...extra,
  };
}

function jsonResult(status, payload, media = "application/json") {
  const body = JSON.stringify(payload);
  const proof = proofOf(body);
  return {
    status,
    headers: baseHeaders({
      "Cache-Control": "no-store",
      "Content-Type": `${media}; charset=utf-8`,
      ETag: proof.etag,
      "X-ERC8004-Response-Hash": proof.hash,
      "Content-Length": proof.length,
    }),
    body,
  };
}

export function notFoundResult() {
  return jsonResult(404, { charged: false, error: "not_found" });
}

function rawHeader(headers, name) {
  if (headers == null) return undefined;
  const want = name.toLowerCase();
  if (typeof headers.get === "function") {
    const value = headers.get(name);
    return value == null ? undefined : String(value);
  }
  for (const [key, value] of Object.entries(headers)) {
    if (key.toLowerCase() !== want) continue;
    if (Array.isArray(value)) return value.map((item) => String(item)).join(", ");
    if (value == null) return undefined;
    return String(value);
  }
  return undefined;
}

function notModified(headers, etag) {
  const raw = rawHeader(headers, "if-none-match");
  if (raw == null) return false;
  for (const part of raw.split(",")) {
    const token = part.trim();
    if (token === "*" || token === etag) return true;
  }
  return false;
}

function normalizeRoute(route, config, reserved) {
  if (route == null || typeof route !== "object") throw new RailConfigError("route");
  const path = String(route.path || "");
  if (!/^\/[A-Za-z0-9._~/-]{0,180}$/.test(path) || path.includes("//") || reserved.has(path)) {
    throw new RailConfigError("route_path");
  }
  const method = String(route.method || "GET").toUpperCase();
  if (!["GET", "POST", "PUT", "PATCH", "DELETE"].includes(method)) throw new RailConfigError("route_method");
  const amount = String(route.amount ?? route.price ?? "");
  if (!/^[0-9]{1,18}$/.test(amount)) throw new RailConfigError("route_amount");
  const currency = String(route.currency || config.currency || "usd");
  if (!/^[A-Za-z]{3,8}$/.test(currency)) throw new RailConfigError("route_currency");
  const intent = String(route.intent || "charge");
  if (!/^[A-Za-z]{3,32}$/.test(intent)) throw new RailConfigError("route_intent");
  const paymentMethod = String(route.paymentMethod || config.paymentMethod || "tempo");
  if (!/^[A-Za-z]{3,32}$/.test(paymentMethod)) throw new RailConfigError("route_payment_method");
  const description = String(route.description || "Paid agent response");
  const network = String(route.network || config.network || "eip155:8453");
  const asset = String(route.asset || config.asset || "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913");
  const payTo = String(route.payTo || config.payTo || "");
  const realm = String(route.realm || "");
  return {
    method,
    path,
    amount,
    currency,
    intent,
    paymentMethod,
    description,
    network,
    asset,
    payTo,
    realm,
    extensions: route.extensions,
    metadata: route.metadata,
  };
}

function challengeInput(origin, route, body) {
  return {
    url: `${origin}${route.path}`,
    description: route.description,
    amount: route.amount,
    network: route.network,
    asset: route.asset,
    payTo: route.payTo,
    httpMethod: route.method,
    realm: route.realm,
    currency: route.currency,
    intent: route.intent,
    paymentMethod: route.paymentMethod,
    extensions: route.extensions,
    metadata: route.metadata,
    body,
  };
}

export function nodeRequest(req) {
  const raw = typeof req.originalUrl === "string"
    ? req.originalUrl
    : (typeof req.url === "string" ? req.url : (req.path || "/"));
  const queryAt = raw.indexOf("?");
  return {
    method: String(req.method || "GET"),
    path: queryAt === -1 ? raw : raw.slice(0, queryAt),
    search: queryAt === -1 ? "" : raw.slice(queryAt),
    headers: req.headers || {},
  };
}

export function applyRailResult(res, result) {
  res.statusCode = result.status;
  for (const [name, value] of Object.entries(result.headers)) res.setHeader(name, value);
  if (result.body == null) res.end();
  else res.end(result.body);
}

export function createAgentRail(config = {}) {
  const discovery = buildDiscoveryDocuments(config);
  const reserved = new Set([
    discovery.catalog.path,
    discovery.serverCard.path,
    discovery.serverCardLegacy.path,
    discovery.registration.path,
    discovery.agentCard.path,
    "/openapi.json",
  ]);
  const routes = (config.routes || []).map((route) => normalizeRoute(route, config, reserved));
  for (const route of routes) {
    if (!route.realm) route.realm = discovery.hostname;
    buildX402Challenge(challengeInput(discovery.origin, route, unpaidQuoteBody("none")));
  }
  const openapi = buildOpenApiDocument({ displayName: discovery.displayName, routes });
  const openapiDoc = { path: "/openapi.json", media: "application/json", body: JSON.stringify(openapi) };
  const mounted = new Map([
    [discovery.catalog.path, discovery.catalog],
    [discovery.serverCard.path, discovery.serverCard],
    [discovery.serverCardLegacy.path, discovery.serverCardLegacy],
    [discovery.registration.path, discovery.registration],
    [discovery.agentCard.path, discovery.agentCard],
    [openapiDoc.path, openapiDoc],
  ]);
  const byMethod = new Map(routes.map((route) => [`${route.method} ${route.path}`, route]));
  const routePaths = new Set(routes.map((route) => route.path));

  function documentResult(doc, method, headers) {
    const proof = proofOf(doc.body);
    const shared = baseHeaders({
      "Cache-Control": "public, max-age=3600",
      "Content-Type": `${doc.media}; charset=utf-8`,
      Allow: "GET, HEAD, OPTIONS",
      ETag: proof.etag,
      "X-ERC8004-Response-Hash": proof.hash,
    });
    if (method === "OPTIONS") return { status: 204, headers: shared, body: null };
    if (method !== "GET" && method !== "HEAD") {
      return jsonResult(405, { charged: false, error: "method_not_allowed" });
    }
    if (notModified(headers, proof.etag)) {
      return { status: 304, headers: { ...shared, "Content-Length": "0" }, body: null };
    }
    if (method === "HEAD") {
      return { status: 200, headers: { ...shared, "Content-Length": proof.length }, body: null };
    }
    return { status: 200, headers: { ...shared, "Content-Length": proof.length }, body: doc.body };
  }

  function paymentResult(route, method, headers) {
    const body = unpaidQuoteBody(isPilotQa(headers) ? "qa" : "none");
    let challenge;
    try {
      challenge = buildX402Challenge(challengeInput(discovery.origin, route, body));
    } catch (error) {
      if (error instanceof RailBudgetError) {
        return jsonResult(503, {
          charged: false,
          code: error.code,
          error: "payment_offer_header_budget",
        }, "application/problem+json");
      }
      throw error;
    }
    if (notModified(headers, challenge.headers.ETag)) {
      return { status: 304, headers: { ...challenge.headers, "Content-Length": "0" }, body: null };
    }
    if (method === "HEAD") return { status: 402, headers: challenge.headers, body: null };
    return { status: 402, headers: challenge.headers, body: challenge.body };
  }

  function handle(request) {
    const method = String(request.method || "GET").toUpperCase();
    const path = request.path || "/";
    const search = request.search || "";
    if (search && (mounted.has(path) || routePaths.has(path))) {
      return jsonResult(400, { charged: false, error: "invalid_query" });
    }
    if (mounted.has(path)) return documentResult(mounted.get(path), method, request.headers || {});
    if (routePaths.has(path)) {
      if (method === "OPTIONS") {
        return {
          status: 204,
          headers: baseHeaders({ Allow: "GET, HEAD, OPTIONS", "Cache-Control": "no-store" }),
          body: null,
        };
      }
      const route = byMethod.get(`${method} ${path}`)
        || (method === "HEAD" ? byMethod.get(`GET ${path}`) : undefined);
      if (!route) return jsonResult(405, { charged: false, error: "method_not_allowed" });
      return paymentResult(route, method, request.headers || {});
    }
    return null;
  }

  return {
    origin: discovery.origin,
    documents: { ...discovery, openapi: openapiDoc },
    openapi,
    routes,
    handle,
  };
}

export { createExpressMiddleware } from "./adapters/express.mjs";
export { createFetchHandler } from "./adapters/fetch.mjs";
export { createVercelHandler } from "./adapters/vercel.mjs";
