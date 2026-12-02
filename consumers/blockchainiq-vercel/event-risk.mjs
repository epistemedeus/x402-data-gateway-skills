import { x402Client, x402HTTPClient } from "@x402/core/client";
import { tool } from "ai";
import { lstatSync } from "node:fs";
import { isAbsolute, join } from "node:path";
import { z } from "zod";

export const blockchainIqPaymentTerms = Object.freeze({
  origin: "https://www.blockchainiq.co",
  network: "eip155:8453",
  asset: "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
  recipient: "0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e",
});
const { origin, network, asset, recipient } = blockchainIqPaymentTerms;
const endpoint = `${origin}/api/x402/v1/event-risk`;
const priceCeiling = 50_000;
const bodyLimit = 256 * 1024;
const client = new x402HTTPClient(new x402Client());

export const eventRiskInput = z.strictObject({
  days: z.number().int().min(1).max(90).describe("Calendar window in days"),
  minImportance: z.union([z.literal(1), z.literal(2), z.literal(3)])
    .describe("Minimum event importance on the provider's 1 to 3 scale"),
});

const safeUrl = z.url().refine(value => {
  const url = new URL(value);
  return url.protocol === "https:" && !url.username && !url.password;
});
const importance = eventRiskInput.shape.minImportance;
const event = z.object({
  id: z.string().min(1),
  date: z.iso.date(),
  time: z.string().regex(/^(?:[01]\d|2[0-3]):[0-5]\d$/).nullable(),
  category: z.enum(["Macro", "Monetary", "Treasury", "Regulatory", "Crypto"]),
  region: z.string().min(1),
  title: z.string().min(1),
  detail: z.string().nullable().optional(),
  importance,
  firm: z.boolean(),
  source: z.string().min(1),
  sourceUrl: safeUrl,
});
export const eventRiskCalendar = z.object({
  source: z.literal("Blockchain IQ"),
  disclaimer: z.string(),
  terms: z.literal("https://www.blockchainiq.co/terms"),
  count: z.number().int().nonnegative(),
  data: z.object({
    from: z.iso.date(),
    days: eventRiskInput.shape.days,
    events: z.array(event),
    highImportance: z.number().int().nonnegative(),
  }),
});

const atomicAmount = z.string().regex(/^[1-9]\d{0,4}$/);
const route = z.object({
  method: z.literal("GET"),
  url: z.string(),
  protocol: z.literal("x402"),
  scheme: z.literal("exact"),
  network: z.literal(network),
  asset: z.literal(asset),
  recipient: z.literal(recipient),
  amountAtomic: atomicAmount,
});
const originalRef = z.strictObject({
  url: z.string(),
  purposeId: z.string().regex(/^[a-z0-9][a-z0-9_-]{2,79}$/),
  intentId: z.string().regex(/^intent_[0-9a-f]{24}$/),
  bindingId: z.string().regex(/^execbind_[0-9a-f]{32}$/),
  amountAtomic: atomicAmount,
});
const attempt = originalRef.pick({ purposeId: true, intentId: true, bindingId: true }).strip();
const receiptId = z.string().regex(/^sddr_[0-9a-f]{64}$/);

export const eventRiskOutput = z.union([
  z.object({ status: z.literal("ok"), receiptId, calendar: eventRiskCalendar }),
  z.object({ status: z.enum(["consent_required", "signer_required"]), offer: route }),
  z.object({ status: z.enum(["payment_unknown", "paid_output_invalid", "payment_failed_reconciled"]), attempt }),
  z.object({
    status: z.literal("unavailable"),
    reason: z.enum([
      "aborted", "transport", "expected_402", "malformed_challenge", "route_mismatch",
      "price_cap", "original_request_mismatch", "original_amount_mismatch", "consent_unavailable",
    ]),
  }),
]);

const offerTerms = z.object({
  scheme: z.string(),
  network: z.string(),
  asset: z.string(),
  payTo: z.string(),
  amount: z.string(),
  maxTimeoutSeconds: z.number().int().positive(),
  extra: z.record(z.string(), z.unknown()),
});
const challenge = z.object({
  x402Version: z.literal(2),
  resource: z.object({ url: z.string(), mimeType: z.literal("application/json") }),
  accepts: z.array(offerTerms).min(1).max(16),
});

function requestUrl({ days, minImportance }) {
  return `${endpoint}?${new URLSearchParams({ days, minImportance })}`;
}

function sameAddress(observed, expected) {
  return typeof observed === "string" && observed.toLowerCase() === expected.toLowerCase();
}

function checkOffer(response, url, maxAtomic) {
  if (response.redirected || (response.url && response.url !== url)) return "route_mismatch";
  if (response.status !== 402) return "expected_402";
  const header = response.headers.get("payment-required");
  if (!header || header.length > 16_384 || !/^[A-Za-z\d+/]+={0,2}$/.test(header)) {
    return "malformed_challenge";
  }
  let decoded;
  try {
    decoded = challenge.parse(client.getPaymentRequiredResponse(name => response.headers.get(name)));
  } catch {
    return "malformed_challenge";
  }
  if (decoded.resource.url !== url) return "route_mismatch";

  const baseOffers = decoded.accepts.filter(offer => offer.network === network && offer.scheme === "exact");
  if (baseOffers.length !== 1) return "route_mismatch";
  const [offer] = baseOffers;
  if (!sameAddress(offer.asset, asset) || !sameAddress(offer.payTo, recipient) ||
      offer.maxTimeoutSeconds > 300 || offer.extra.name !== "USD Coin" || offer.extra.version !== "2" ||
      ![undefined, "eip3009"].includes(offer.extra.assetTransferMethod) ||
      ![undefined, "authorization"].includes(offer.extra.paymentFlow)) return "route_mismatch";
  if (!/^[1-9]\d{0,19}$/.test(offer.amount)) return "malformed_challenge";
  if (BigInt(offer.amount) > BigInt(maxAtomic)) return "price_cap";
  return { method: "GET", url, protocol: "x402", scheme: "exact", network, asset, recipient, amountAtomic: offer.amount };
}

async function withinDeadline(signal, action) {
  signal.throwIfAborted();
  let abort;
  const stopped = new Promise((_, reject) => {
    abort = () => reject(signal.reason);
    signal.addEventListener("abort", abort, { once: true });
  });
  try {
    return await Promise.race([stopped, Promise.resolve().then(() => {
      signal.throwIfAborted();
      return action();
    })]);
  } finally {
    signal.removeEventListener("abort", abort);
  }
}

async function probe(fetchImpl, url, maxAtomic, signal) {
  try {
    return await withinDeadline(signal, async () => {
      const response = await fetchImpl(url, {
        method: "GET",
        headers: { accept: "application/json" },
        redirect: "error",
        credentials: "omit",
        cache: "no-store",
        referrerPolicy: "no-referrer",
        signal,
      });
      void response.body?.cancel().catch(() => {});
      return checkOffer(response, url, maxAtomic);
    });
  } catch {
    return signal.aborted ? "aborted" : "transport";
  }
}

export function matchesEventRiskInput(calendar, input) {
  return calendar.data.days === input.days && calendar.count === calendar.data.events.length &&
    calendar.data.highImportance <= calendar.count &&
    calendar.data.events.every(row => row.importance >= input.minImportance);
}

function receiveCalendar(received, original, input, maxAtomic) {
  const ref = attempt.parse(original);
  if (received.phase === "failed_reconciled") return { status: "payment_failed_reconciled", attempt: ref };
  if (received.phase !== "completed") return { status: "payment_unknown", attempt: ref };
  const { settlement, body } = received;
  if (settlement?.httpStatus !== 200 || settlement.state !== "reconciled" ||
      !receiptId.safeParse(settlement.receiptId).success ||
      settlement.amountAtomic !== original.amountAtomic ||
      BigInt(settlement.amountAtomic) > BigInt(maxAtomic)) {
    return { status: "payment_unknown", attempt: ref };
  }
  let data;
  if (Buffer.isBuffer(body) && body.length <= bodyLimit) {
    try {
      data = eventRiskCalendar.parse(JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(body)));
    } catch {
      // The existing attempt still owns the payment when delivery cannot be used.
    }
  }
  if (!data || !matchesEventRiskInput(data, input)) {
    return { status: "paid_output_invalid", attempt: ref };
  }
  return { status: "ok", receiptId: settlement.receiptId, calendar: data };
}

/**
 * Bind the existing buyer's durable receiver to its original state directory.
 * Pass the caller's installed durable-execution.mjs exports as `durable`.
 */
export function createBuyerReceiver({ durable, stateDirectory }) {
  if (!isAbsolute(stateDirectory)) throw new Error("The existing buyer state directory must be absolute.");
  const ledgerPath = join(stateDirectory, "ledger.json");
  return original => {
    if (!lstatSync(ledgerPath, { throwIfNoEntry: false })?.isFile()) return { phase: "unknown" };
    const { attempts } = durable.loadDurableLedger(stateDirectory);
    const related = Object.values(attempts).filter(row => row.purposeId === original.purposeId);
    if (related.length === 0) return { phase: "ready" };
    const [row] = related;
    if (related.length !== 1 || row.intentId !== original.intentId || row.bindingId !== original.bindingId ||
        row.url !== original.url || row.method !== "GET" || row.protocol !== "x402" ||
        row.amountAtomic !== original.amountAtomic || row.network !== network ||
        !sameAddress(row.asset, asset) || !sameAddress(row.recipient, recipient)) {
      return { phase: "unknown" };
    }
    if (row.phase === "failed_reconciled") return { phase: row.phase };
    if (row.phase !== "completed" || row.terminal?.kind !== "receipt" || row.terminal.settled !== true ||
        row.terminal.outputValid !== true || row.terminal.amountAtomic !== row.amountAtomic) return { phase: "unknown" };
    return {
      phase: "completed",
      settlement: {
        receiptId: row.terminal.receiptId,
        state: row.terminal.settlementState,
        httpStatus: row.terminal.httpStatus,
        amountAtomic: row.amountAtomic,
      },
      body: durable.readExecutionBody(row),
    };
  };
}

export function createEventRiskTool({ fetchImpl = fetch, maxAtomic = priceCeiling, timeoutMs = 15_000, payment } = {}) {
  z.number().int().min(0).max(priceCeiling).parse(maxAtomic);
  z.number().int().min(1).max(60_000).parse(timeoutMs);
  const original = payment ? Object.freeze(originalRef.parse(payment.original)) : null;
  const { receiveOriginal, requestConsent, executeAuthorized } = payment ?? {};
  let running = false;
  let handedOff = false;

  return tool({
    description: "Read scheduled market-moving releases, rate decisions, auctions and crypto events. The host controls any x402 purchase.",
    inputSchema: eventRiskInput,
    outputSchema: eventRiskOutput,
    strict: true,
    async execute(rawInput, { abortSignal } = {}) {
      const input = eventRiskInput.parse(rawInput);
      const url = requestUrl(input);
      if (original && original.url !== url) return { status: "unavailable", reason: "original_request_mismatch" };
      const unavailable = reason => ({ status: "unavailable", reason });
      const unknown = () => ({ status: "payment_unknown", attempt: attempt.parse(original) });
      const receive = signal => withinDeadline(signal, () => receiveOriginal(original, { signal }));
      if (original && (running || typeof receiveOriginal !== "function")) return unknown();

      const controller = new AbortController();
      const deadline = setTimeout(() => controller.abort(), timeoutMs);
      const signal = abortSignal ? AbortSignal.any([controller.signal, abortSignal]) : controller.signal;
      running = Boolean(original);
      let ready = !original;
      try {
        if (original) {
          const prior = await receive(signal);
          if (prior.phase !== "ready") return receiveCalendar(prior, original, input, maxAtomic);
          if (handedOff) return unknown();
          ready = true;
        }
        const offer = await probe(fetchImpl, url, maxAtomic, signal);
        if (typeof offer === "string") return unavailable(offer);
        if (!original || typeof requestConsent !== "function") return { status: "consent_required", offer };
        if (typeof executeAuthorized !== "function") return { status: "signer_required", offer };
        if (offer.amountAtomic !== original.amountAtomic) return unavailable("original_amount_mismatch");
        const approved = await withinDeadline(signal, () => requestConsent(Object.freeze(offer), { original, signal }));
        if (approved !== true) return { status: "consent_required", offer };

        signal.throwIfAborted();
        handedOff = true;
        try {
          await withinDeadline(signal, () => executeAuthorized(offer, { original, signal }));
        } catch {
          // The executor's return value can be lost after a payment is sent.
        }
        return receiveCalendar(await receive(signal), original, input, maxAtomic);
      } catch {
        if (!ready || handedOff) return unknown();
        return unavailable(signal.aborted ? "aborted" : "consent_unavailable");
      } finally {
        clearTimeout(deadline);
        running = false;
      }
    },
  });
}
