// Compact x402 PAYMENT-REQUIRED challenges with a hard HTTP/1 byte budget.

import { assertNoForbiddenPii, containsIdentityMarker } from "./attribution.mjs";
import { keccak256Prefixed } from "./keccak256.mjs";
import { buildMppChallenge } from "./mpp-offers.mjs";
import { bytesToBase64, quotedSha256Etag } from "./sha256.mjs";

export const PAYMENT_VALUE_LIMIT = 6500;
export const HTTP1_BLOCK_LIMIT = 8192;
export const EXPOSE_HEADERS = "PAYMENT-REQUIRED, WWW-Authenticate, Payment-Receipt, ETag, X-ERC8004-Response-Hash";

const ADDRESS = /^0x[0-9a-fA-F]{40}$/;
const HTTP_METHODS = new Set(["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"]);
const PROTECTED_HEADERS = new Set([
  "content-type",
  "content-length",
  "cache-control",
  "access-control-allow-origin",
  "access-control-allow-methods",
  "access-control-allow-headers",
  "access-control-expose-headers",
  "allow",
  "payment-required",
  "www-authenticate",
  "etag",
  "x-erc8004-response-hash",
  "x-content-type-options",
]);

export class RailBudgetError extends Error {
  constructor(code) {
    super(code);
    this.name = "RailBudgetError";
    this.code = code;
  }
}

export function unpaidQuoteBody(partition) {
  return JSON.stringify({
    buyerMetrics: false,
    charged: false,
    error: "payment_required",
    falseEdgesAdmitted: 0,
    isReceipt: false,
    partition: partition === "qa" ? "qa" : "none",
  });
}

export function estimateHttp1Block(headers) {
  const encoder = new TextEncoder();
  let total = encoder.encode("HTTP/1.1 402 Payment Required\r\n").length;
  const entries = Array.isArray(headers) ? headers : Object.entries(headers);
  for (const [name, value] of entries) total += encoder.encode(`${name}: ${value}\r\n`).length;
  return total + 2;
}

function defaultBazaar(method) {
  const httpMethod = method === "HEAD" ? "GET" : method;
  const input = httpMethod === "GET"
    ? { type: "http", method: "GET" }
    : { type: "http", method: httpMethod, bodyType: "json" };
  return {
    info: { input, output: { type: "json" } },
    schema: {
      $schema: "https://json-schema.org/draft/2020-12/schema",
      type: "object",
      properties: {
        input: {
          type: "object",
          properties: {
            type: { type: "string", const: "http" },
            method: { type: "string", const: input.method },
          },
          required: ["type", "method"],
          additionalProperties: false,
        },
      },
      required: ["input"],
    },
  };
}

function assertClean(value) {
  if (typeof value === "string") {
    if (containsIdentityMarker(value)) throw new RailBudgetError("challenge_pii");
    return;
  }
  if (Array.isArray(value)) {
    for (const item of value) assertClean(item);
    return;
  }
  if (value && typeof value === "object") {
    try {
      assertNoForbiddenPii(value);
    } catch (error) {
      throw new RailBudgetError(error.code || "forbidden_pii");
    }
    for (const item of Object.values(value)) assertClean(item);
  }
}

function httpMethodOf(input) {
  const explicit = input.httpMethod || input.method || "GET";
  const method = String(explicit).toUpperCase();
  if (!HTTP_METHODS.has(method)) throw new RailBudgetError("method");
  return method;
}

function resolveBazaar(input, method) {
  const supplied = input.bazaar || (input.extensions && input.extensions.bazaar);
  if (supplied == null) return defaultBazaar(method);
  if (typeof supplied !== "object" || Array.isArray(supplied) || supplied.info == null || supplied.schema == null) {
    throw new RailBudgetError("bazaar_required");
  }
  return supplied;
}

export function buildX402Challenge(input = {}) {
  const amount = String(input.amount ?? input.price ?? "");
  if (!/^[0-9]{1,18}$/.test(amount)) throw new RailBudgetError("amount");
  const network = String(input.network || "eip155:8453");
  if (!/^[A-Za-z0-9:_-]{3,64}$/.test(network)) throw new RailBudgetError("network");
  const asset = String(input.asset || "");
  const payTo = String(input.payTo || "");
  if (!ADDRESS.test(asset) || !ADDRESS.test(payTo)) throw new RailBudgetError("address");
  let resourceUrl;
  try {
    resourceUrl = new URL(String(input.url || ""));
  } catch {
    throw new RailBudgetError("resource_url");
  }
  if (resourceUrl.protocol !== "https:" || resourceUrl.username || resourceUrl.password) {
    throw new RailBudgetError("resource_url");
  }
  const description = String(input.description ?? "Paid agent response");
  if (description.length < 1) throw new RailBudgetError("description");
  const mimeType = String(input.mimeType || "application/json");
  if (!/^[\w.+-]{1,64}\/[\w.+-]{1,64}$/.test(mimeType)) throw new RailBudgetError("mime");
  const method = httpMethodOf(input);
  const bazaar = resolveBazaar(input, method);
  const extensions = {};
  if (input.metadata != null) extensions.metadata = input.metadata;
  if (input.extensions && typeof input.extensions === "object" && !Array.isArray(input.extensions)) {
    for (const [key, value] of Object.entries(input.extensions)) {
      if (key !== "bazaar") extensions[key] = value;
    }
  }
  extensions.bazaar = bazaar;
  assertClean(description);
  assertClean(extensions);
  const document = {
    x402Version: 2,
    error: "Payment required",
    resource: { url: resourceUrl.toString(), description, mimeType },
    accepts: [{
      scheme: "exact",
      network,
      amount,
      asset,
      payTo,
      maxTimeoutSeconds: Number.isInteger(input.maxTimeoutSeconds) ? input.maxTimeoutSeconds : 60,
    }],
    extensions,
  };
  let json;
  try {
    json = JSON.stringify(document);
  } catch {
    throw new RailBudgetError("payment_required_value");
  }
  const value = bytesToBase64(new TextEncoder().encode(json));
  const valueBytes = value.length;
  if (valueBytes > PAYMENT_VALUE_LIMIT) throw new RailBudgetError("payment_required_value");
  const body = typeof input.body === "string" ? input.body : unpaidQuoteBody("none");
  let www;
  try {
    www = input.wwwAuthenticate || buildMppChallenge({
      realm: input.mpp?.realm || input.realm,
      amount: input.mpp?.amount || amount,
      currency: input.mpp?.currency || input.currency || "usd",
      intent: input.mpp?.intent || input.intent || "charge",
      paymentMethod: input.mpp?.method || input.paymentMethod || "tempo",
      description: input.mpp?.description || "Paid agent response",
    });
  } catch (error) {
    throw new RailBudgetError(error.code || "mpp_param");
  }
  const pairs = [
    ["Content-Type", "application/json; charset=utf-8"],
    ["Content-Length", String(new TextEncoder().encode(body).length)],
    ["Cache-Control", "no-store"],
    ["Access-Control-Allow-Origin", "*"],
    ["Access-Control-Allow-Methods", "GET, HEAD, OPTIONS"],
    ["Access-Control-Allow-Headers", "Accept, Content-Type, If-None-Match"],
    ["Access-Control-Expose-Headers", EXPOSE_HEADERS],
    ["Allow", "GET, HEAD, OPTIONS"],
    ["PAYMENT-REQUIRED", value],
    ["WWW-Authenticate", www],
    ["ETag", quotedSha256Etag(body)],
    ["X-ERC8004-Response-Hash", keccak256Prefixed(body)],
    ["X-Content-Type-Options", "nosniff"],
  ];
  if (input.extraHeaders && typeof input.extraHeaders === "object") {
    for (const [name, raw] of Object.entries(input.extraHeaders)) {
      if (!/^[A-Za-z0-9-]{1,64}$/.test(name) || PROTECTED_HEADERS.has(name.toLowerCase())) {
        throw new RailBudgetError("header_name");
      }
      const headerValue = String(raw);
      if (/[\r\n]/.test(headerValue)) throw new RailBudgetError("header_value");
      pairs.push([name, headerValue]);
    }
  }
  const blockBytes = estimateHttp1Block(pairs);
  if (blockBytes >= HTTP1_BLOCK_LIMIT) throw new RailBudgetError("http1_header_block");
  return {
    document,
    value,
    valueBytes,
    blockBytes,
    body,
    headers: Object.fromEntries(pairs),
  };
}

export const STOCK_CHALLENGE = buildX402Challenge({
  url: "https://example.com/paid",
  description: "Paid agent response",
  amount: "1",
  network: "eip155:8453",
  asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
  payTo: "0x1111111111111111111111111111111111111111",
  realm: "example.com",
  currency: "usd",
  intent: "charge",
  paymentMethod: "tempo",
  body: unpaidQuoteBody("none"),
});
