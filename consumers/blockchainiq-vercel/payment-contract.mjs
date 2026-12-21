import { x402HTTPClient, x402Client } from "@x402/fetch";
import { z } from "zod";
import { digestOf } from "../../skills/received-useful-work/scripts/delivery-contracts/contracts.mjs";
import {
  blockchainIqPaymentTerms, eventRiskCalendar, eventRiskInput, matchesEventRiskInput,
} from "./event-risk.mjs";

export const { origin, network, asset, recipient } = blockchainIqPaymentTerms;
export const outputLimit = 256 * 1024;
export const address = z.string().regex(/^0x[0-9a-f]{40}$/i);
export const hash = z.string().regex(/^0x[0-9a-f]{64}$/i);
export const sameAddress = (value, expected) => address.safeParse(value).success && value.toLowerCase() === expected.toLowerCase();

const http = new x402HTTPClient(new x402Client());
const briefPath = "/api/x402/v1/brief";
const eventRiskPath = "/api/x402/v1/event-risk";
const mediaType = "application/json";
const brief = z.object({
  source: z.literal("Blockchain IQ"),
  disclaimer: z.string(),
  terms: z.literal(`${origin}/terms`),
  flagCount: z.number().int().nonnegative(),
  eventCount: z.number().int().nonnegative(),
  data: z.object({
    asOf: z.iso.datetime(),
    coins: z.array(z.object({
      coinId: z.string().min(1),
      symbol: z.string().regex(/^(btc|eth|sol|xrp)$/i),
      price: z.number().nonnegative().nullable(),
      change24h: z.number().nullable(),
      change7d: z.number().nullable(),
      change30d: z.number().nullable(),
      marketCapRank: z.number().int().positive().nullable(),
      priceSource: z.literal("biq"),
    })).min(1).max(4),
    events: z.array(z.object({
      date: z.iso.date(),
      time: z.string().regex(/^(?:[01]\d|2[0-3]):[0-5]\d$/).nullable(),
      title: z.string().min(1),
      category: z.string().min(1),
      importance: eventRiskInput.shape.minImportance,
    })),
    flags: z.array(z.string().min(1)),
  }),
});
function matchesBrief(body) {
  const { coins, events, flags } = body.data;
  return body.flagCount === flags.length && body.eventCount === events.length &&
    new Set(coins.map(coin => coin.coinId)).size === coins.length &&
    new Set(coins.map(coin => coin.symbol.toLowerCase())).size === coins.length;
}

const outputContracts = {
  [briefPath]: { amountAtomic: "10000", schema: brief },
  [eventRiskPath]: { amountAtomic: "50000", schema: eventRiskCalendar },
};
for (const [path, contract] of Object.entries(outputContracts)) {
  contract.digest = digestOf({ path, version: 1, httpStatus: 200, mediaType, outputLimit, schema: z.toJSONSchema(contract.schema) });
}

export class RunnerError extends Error {}
export class ExactPriceError extends RunnerError {}

export function bindRequest(rawUrl) {
  let url;
  try {
    url = new URL(rawUrl);
  } catch {
    throw new RunnerError("Supply an exact BlockchainIQ URL with --url.");
  }
  const contract = Object.hasOwn(outputContracts, url.pathname) && outputContracts[url.pathname];
  if (url.origin !== origin || !contract) throw new RunnerError("URL is outside the two BlockchainIQ resources.");

  const eventRisk = url.pathname === eventRiskPath;
  let canonical = `${origin}${url.pathname}`;
  let input = eventRisk ? { days: 7, minImportance: 1 } : null;
  if (eventRisk && url.search) {
    const parsed = eventRiskInput.safeParse({
      days: Number(url.searchParams.get("days")),
      minImportance: Number(url.searchParams.get("minImportance")),
    });
    if (!parsed.success) throw new RunnerError("Event Risk requires days 1 to 90 and minImportance 1 to 3.");
    input = parsed.data;
    canonical += `?${new URLSearchParams(input)}`;
  }
  if (rawUrl !== canonical) throw new RunnerError("Use the exact resource URL and canonical query, without credentials or fragments.");
  return {
    url: canonical,
    input,
    schema: contract.schema,
    binding: Object.freeze({
      method: "GET", url: canonical, origin, network, asset, recipient,
      amountAtomic: contract.amountAtomic, maxAtomic: contract.amountAtomic,
      outputContractSha256: contract.digest,
    }),
  };
}

const offerTerms = z.strictObject({
  scheme: z.literal("exact"),
  network: z.string(),
  asset: z.string(),
  payTo: z.string(),
  amount: z.string().regex(/^[1-9]\d{0,19}$/),
  maxTimeoutSeconds: z.number().int().min(1).max(300),
  extra: z.record(z.string(), z.unknown()),
});
const evmExtra = z.strictObject({
  name: z.literal("USD Coin"),
  version: z.literal("2"),
  assetTransferMethod: z.literal("eip3009").optional(),
  paymentFlow: z.literal("authorization").optional(),
});
const solanaExtra = z.strictObject({ feePayer: z.string().regex(/^[1-9A-HJ-NP-Za-km-z]{32,44}$/) });
const solana = "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp";
const rails = new Map([
  [network, { asset, recipient, extra: evmExtra }],
  ["eip155:137", { asset: "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", recipient, extra: evmExtra }],
  [solana, {
    asset: "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
    recipient: "HJF8qQWbgwHM3yzVSnsGDupTaZ2mfpjwwyzUfgqwvZUu",
    extra: solanaExtra,
  }],
]);
const challenge = z.strictObject({
  x402Version: z.literal(2),
  error: z.string().optional(),
  resource: z.strictObject({
    url: z.string(),
    mimeType: z.literal(mediaType),
    description: z.string().optional(),
    serviceName: z.string().optional(),
    tags: z.array(z.string()).optional(),
  }),
  accepts: z.array(offerTerms).min(1).max(3),
  extensions: z.strictObject({
    bazaar: z.strictObject({
      info: z.strictObject({
        input: z.strictObject({
          type: z.literal("http"),
          method: z.literal("GET"),
          queryParams: z.record(z.string(), z.unknown()).optional(),
        }),
        output: z.strictObject({ type: z.literal("json"), example: z.unknown() }),
      }),
      schema: z.record(z.string(), z.unknown()),
    }),
  }),
});

export function boundedBase64(value, limit) {
  return typeof value === "string" && value.length <= limit &&
    /^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(value) &&
    Boolean(value) && Buffer.from(value, "base64").toString("base64") === value;
}

function quoteRailMatches(offer, rail) {
  const equal = offer.network === solana ? (left, right) => left === right : sameAddress;
  return rail && equal(offer.asset, rail.asset) && equal(offer.payTo, rail.recipient) &&
    rail.extra.safeParse(offer.extra).success;
}

export function validateQuote(response, route) {
  if (response.status !== 402) throw new RunnerError("The unsigned request did not return HTTP 402.");
  if (!boundedBase64(response.headers.get("payment-required"), 16_384)) {
    throw new RunnerError("Malformed x402 v2 payment requirements.");
  }
  let decoded;
  try {
    decoded = challenge.parse(http.getPaymentRequiredResponse(name => response.headers.get(name)));
  } catch {
    throw new RunnerError("Unsupported x402 v2 quote or facilitator requirements.");
  }
  const seen = new Set(decoded.accepts.map(offer => offer.network));
  const base = decoded.accepts.find(offer => offer.network === network);
  const mismatch = "Quote differs from the exact resource or catalog payment terms.";
  if (!base || seen.size !== decoded.accepts.length ||
      decoded.accepts.some(offer => !quoteRailMatches(offer, rails.get(offer.network))) ||
      decoded.resource.url !== route.url) {
    throw new RunnerError(mismatch);
  }

  // Bazaar queryParams and output.example are discovery examples. The full
  // resource URL binds the query. The local endpoint schema validates delivery.
  const example = route.schema.safeParse(decoded.extensions.bazaar.info.output.example);
  const { amountAtomic } = route.binding;
  if (decoded.accepts.some(offer => offer.amount !== amountAtomic)) {
    if (example.success && BigInt(base.amount) > BigInt(amountAtomic)) throw new ExactPriceError(mismatch);
    throw new RunnerError(mismatch);
  }
  if (!example.success) throw new RunnerError("Quote advertises an unexpected endpoint output contract.");
  return { decoded, base };
}

export function parseOutput(response, route) {
  if (response.httpStatus !== 200 || response.mediaType !== mediaType || typeof response.body !== "string") return null;
  try {
    const parsed = route.schema.parse(JSON.parse(response.body));
    return (route.input ? matchesEventRiskInput(parsed, route.input) : matchesBrief(parsed)) ? parsed : null;
  } catch {
    return null;
  }
}

const settle = z.object({
  success: z.literal(true),
  network: z.literal(network),
  payer: address.optional(),
  transaction: hash,
  amount: z.string().optional(),
  asset: address.optional(),
  recipient: address.optional(),
  payTo: address.optional(),
});

export function readSettlement(header, { payer, binding }) {
  if (!boundedBase64(header, 8192)) return null;
  try {
    const result = settle.parse(http.getPaymentSettleResponse(name => name === "PAYMENT-RESPONSE" ? header : null));
    if (result.payer && !sameAddress(result.payer, payer) ||
        result.amount !== undefined && result.amount !== binding.amountAtomic ||
        result.asset && !sameAddress(result.asset, binding.asset) ||
        [result.recipient, result.payTo].some(value => value && !sameAddress(value, binding.recipient))) return null;
    return result;
  } catch {
    return null;
  }
}
