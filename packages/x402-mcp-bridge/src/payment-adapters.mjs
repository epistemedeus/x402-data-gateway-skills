// SPDX-License-Identifier: MIT
// Official x402 and MPP clients run only after Spend Guard has approved the quote.
// @x402/fetch decodes PAYMENT-REQUIRED and builds the payment payload.
// mppx decodes WWW-Authenticate: Payment. Its package root also loads viem.

import { x402Client, x402HTTPClient } from "@x402/fetch";
import { Challenge } from "mppx";
import { filterPaymentHeaders } from "./payment-headers.mjs";
import { parseMppAuthenticate, parseX402Required } from "./quote-parser.mjs";

function headerGetter(value) {
  return (name) => (String(name).toLowerCase() === "payment-required" ? value : null);
}

function decodeX402(headerValue) {
  const client = new x402Client();
  client.setSpendControls(false);
  const httpClient = new x402HTTPClient(client);
  return httpClient.getPaymentRequiredResponse(headerGetter(headerValue));
}

function publicMpp(challenge) {
  if (!challenge || typeof challenge !== "object") return null;
  const request = challenge.request && typeof challenge.request === "object" ? challenge.request : {};
  return {
    id: challenge.id || null,
    method: challenge.method || null,
    intent: challenge.intent || null,
    realm: challenge.realm || null,
    amount: request.amount == null ? null : String(request.amount),
    currency: request.currency == null ? null : String(request.currency),
    recipient: request.recipient == null ? null : String(request.recipient),
    network: request.network == null ? null : String(request.network),
  };
}

export function inspectPaymentChallenge({ paymentRequired, wwwAuthenticate } = {}) {
  if (paymentRequired) {
    const parsed = parseX402Required(paymentRequired);
    if (!parsed.ok) {
      return { ok: false, protocol: "x402", adapter: "x402", parsed, official: null, reason: parsed.reason };
    }
    let official = null;
    try {
      official = decodeX402(paymentRequired);
    } catch {
      official = null;
    }
    if (!official || !Array.isArray(official.accepts) || official.accepts.length === 0) {
      return { ok: false, protocol: "x402", adapter: "x402", parsed, official: null, reason: "x402_decode_failed" };
    }
    return { ok: true, protocol: "x402", adapter: "x402", parsed, official, reason: null };
  }
  if (wwwAuthenticate) {
    const parsed = parseMppAuthenticate(wwwAuthenticate);
    if (!parsed.ok) {
      return { ok: false, protocol: "mpp", adapter: "mpp", parsed, official: null, reason: parsed.reason };
    }
    let official = null;
    try {
      official = Challenge.fromHeaders(new Headers({ "www-authenticate": wwwAuthenticate }));
    } catch {
      official = null;
    }
    if (!official || official.method == null) {
      return { ok: false, protocol: "mpp", adapter: "mpp", parsed, official: null, reason: "mpp_decode_failed" };
    }
    return { ok: true, protocol: "mpp", adapter: "mpp", parsed, official, reason: null };
  }
  return {
    ok: false,
    protocol: null,
    adapter: null,
    parsed: { ok: false, reason: "missing_header", bytes: 0 },
    official: null,
    reason: "missing_header",
  };
}

function coded(code, message = code) {
  const error = new Error(message);
  error.code = code;
  return error;
}

function signerQuote({ protocol, parsed, official, challenge, resourceUrl, requirements }) {
  return {
    protocol,
    version: protocol === "x402" ? (official && official.x402Version) || parsed.version : null,
    resourceUrl,
    bytes: parsed.bytes,
    offer: parsed.offer,
    challenge,
    paymentRequired: protocol === "x402" ? official : null,
    paymentChallenge: protocol === "mpp" ? publicMpp(official) : null,
    requirements: requirements || null,
  };
}

async function readSigner(signer, quote) {
  let signed;
  try {
    signed = await signer(quote);
  } catch (error) {
    const wrapped = coded("signer_failed", "signer_failed");
    wrapped.cause = error;
    throw wrapped;
  }
  const headers = filterPaymentHeaders(signed && (signed.headers || signed));
  if (Object.keys(headers).length) return { headers, payload: null };
  if (signed && signed.payload && typeof signed.payload === "object") {
    return { headers: null, payload: signed.payload, x402Version: signed.x402Version || null };
  }
  return { headers: {}, payload: null };
}

function matchingAccept(official, offer) {
  const accepts = Array.isArray(official.accepts) ? official.accepts : [];
  const wantedPay = offer && offer.payTo ? String(offer.payTo).toLowerCase() : null;
  const wantedAmount = offer && offer.amount != null ? String(offer.amount) : null;
  return accepts.find((item) => {
    if (!item || typeof item !== "object") return false;
    if (offer && offer.network && item.network !== offer.network) return false;
    if (wantedAmount && String(item.amount ?? item.maxAmountRequired) !== wantedAmount) return false;
    if (wantedPay && String(item.payTo || "").toLowerCase() !== wantedPay) return false;
    return true;
  }) || accepts[0];
}

async function createX402Headers({ approved, official, parsed, challenge, resourceUrl, signer }) {
  const client = new x402Client();
  // The library default cap is not our Spend Guard. Disable it so this guard stays in front.
  client.setSpendControls(false);
  client.onBeforePaymentCreation(async () => {
    if (!approved) return { abort: true, reason: "spend_guard" };
    return undefined;
  });
  const accept = matchingAccept(official, parsed.offer);
  const network = accept && accept.network ? accept.network : parsed.offer.network;
  const scheme = {
    scheme: (accept && accept.scheme) || "exact",
    async createPaymentPayload(x402Version, requirements) {
      const signed = await readSigner(signer, signerQuote({
        protocol: "x402",
        parsed,
        official,
        challenge,
        resourceUrl,
        requirements,
      }));
      scheme.signed = signed;
      if (signed.payload) {
        return { x402Version: signed.x402Version || x402Version, payload: signed.payload };
      }
      return { x402Version, payload: { external: true } };
    },
  };
  if (official.x402Version === 1) client.registerV1(String(network), scheme);
  else client.register(network, scheme);
  const httpClient = new x402HTTPClient(client);
  let payload;
  try {
    payload = await client.createPaymentPayload(official);
  } catch (error) {
    if (error && error.code === "signer_failed") throw error;
    if (scheme.signed && scheme.signed.headers && Object.keys(scheme.signed.headers).length) {
      return scheme.signed.headers;
    }
    const aborted = String(error && error.message || "");
    if (aborted.startsWith("Payment creation aborted:")) {
      throw coded(aborted.slice("Payment creation aborted:".length).trim() || "spend_guard");
    }
    const wrapped = coded("payment_adapter_failed", "payment_adapter_failed");
    wrapped.cause = error;
    throw wrapped;
  }
  if (scheme.signed && scheme.signed.headers && Object.keys(scheme.signed.headers).length) {
    return scheme.signed.headers;
  }
  if (scheme.signed && scheme.signed.payload) {
    return filterPaymentHeaders(httpClient.encodePaymentSignatureHeader(payload));
  }
  return {};
}

async function createMppHeaders({ approved, official, parsed, challenge, resourceUrl, signer }) {
  if (!approved) throw coded("spend_guard");
  const signed = await readSigner(signer, signerQuote({
    protocol: "mpp",
    parsed,
    official,
    challenge,
    resourceUrl,
    requirements: null,
  }));
  return signed.headers || {};
}

export async function createGuardedPaymentHeaders({
  approved,
  protocol,
  official,
  parsed,
  challenge,
  resourceUrl,
  signer,
}) {
  if (typeof signer !== "function") throw coded("signer_missing");
  if (protocol === "x402") {
    return createX402Headers({ approved: approved === true, official, parsed, challenge, resourceUrl, signer });
  }
  if (protocol === "mpp") {
    return createMppHeaders({ approved: approved === true, official, parsed, challenge, resourceUrl, signer });
  }
  throw coded("unsupported_protocol");
}
