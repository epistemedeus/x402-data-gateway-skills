import { randomUUID, createHash } from "node:crypto";
import { constants } from "node:fs";
import { open, realpath } from "node:fs/promises";
import { request as httpsRequest } from "node:https";
import { basename, dirname, join, resolve } from "node:path";
import { Readable } from "node:stream";
import { fileURLToPath } from "node:url";
import { isDeepStrictEqual, parseArgs } from "node:util";
import { wrapFetchWithPayment, x402Client } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm/exact/client";
import { durableReplace } from "../../skills/received-useful-work/scripts/delivery-contracts/durable.mjs";
import { publishedExactPriceHelp, publishedSuccessorInstructions } from "./commons-help.mjs";
import {
  address, asset, bindRequest, ExactPriceError, hash, network, origin, outputLimit, parseOutput,
  readSettlement, recipient, RunnerError, sameAddress, validateQuote,
} from "./payment-contract.mjs";

const partnerHeader = "x-biq-partner-key";
const journalVersion = "blockchainiq.x402-attempt.v1";
const fileLimit = 512 * 1024;
const digest = bytes => createHash("sha256").update(bytes).digest("hex");

function fetchOnce(request) {
  // One fresh HTTPS connection. A signed GET must not inherit connection
  // pooling, redirect handling, or automatic replay from a global dispatcher.
  return new Promise((resolve, reject) => {
    const outgoing = httpsRequest(request.url, {
      method: request.method,
      headers: Object.fromEntries(request.headers),
      agent: false,
      signal: request.signal,
    }, incoming => {
      incoming.on("error", reject);
      try {
        const headers = new Headers();
        for (const [name, values] of Object.entries(incoming.headersDistinct)) {
          for (const value of values) headers.append(name, value);
        }
        const status = incoming.statusCode;
        const bodyless = [204, 205, 304].includes(status);
        if (bodyless) incoming.resume();
        resolve(new Response(bodyless ? null : Readable.toWeb(incoming), { status, headers }));
      } catch (error) {
        incoming.destroy();
        reject(error);
      }
    });
    outgoing.on("error", reject);
    outgoing.end();
  });
}

function discard(response) {
  void response.body?.cancel().catch(() => {});
}

function guardedTransport(route, fetchImpl, partnerKey) {
  return async (request, signed) => {
    if (request.url !== route.url || new URL(request.url).origin !== origin ||
        request.method !== "GET" || request.redirect !== "error" || request.body ||
        request.headers.has("x-payment") || request.headers.has("x-payment-signature") ||
        request.headers.has("payment-signature") !== signed) {
      throw new RunnerError("Blocked a request outside the authorized x402 exchange.");
    }

    request.signal.throwIfAborted();
    const headers = new Headers({ accept: "application/json", "accept-encoding": "identity" });
    if (signed) headers.set("payment-signature", request.headers.get("payment-signature"));
    if (partnerKey) headers.set(partnerHeader, partnerKey);
    const response = await fetchImpl(new Request(request, {
      headers, redirect: "error", credentials: "omit", cache: "no-store", referrerPolicy: "no-referrer",
    }));
    if (response.status >= 300 && response.status < 400 || response.redirected ||
        response.url && response.url !== route.url) {
      discard(response);
      throw new RunnerError("Blocked a redirect or unexpected response URL.");
    }
    return response;
  };
}

async function readAttempt(path, binding) {
  let file;
  try {
    file = await open(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
  } catch (error) {
    if (error.code === "ENOENT") return null;
    throw new RunnerError("The existing attempt file could not be opened safely.");
  }
  let row;
  try {
    const stat = await file.stat();
    if (!stat.isFile() || stat.size > fileLimit) throw new Error();
    row = JSON.parse(await file.readFile("utf8"));
  } catch {
    throw new RunnerError("The attempt file is unreadable. Keep it for reconciliation.");
  } finally {
    await file.close();
  }
  if (row?.version !== journalVersion || !isDeepStrictEqual(row.binding, binding) ||
      !/^[a-f\d-]{36}$/.test(row.id) || !address.safeParse(row.payer).success ||
      row.authorizationNonce !== null && !hash.safeParse(row.authorizationNonce).success) {
    throw new RunnerError("The attempt file does not match the exact request binding. Keep it for reconciliation.");
  }
  return row;
}

function receiveAttempt(row, route, replayed) {
  const { binding, id, payer, authorizationNonce, response } = row;
  const receipt = readSettlement(response?.paymentResponse, row);
  const result = {
    status: "payment_unknown",
    replayed,
    attempt: { id, binding, payer, authorizationNonce },
    settlement: { status: "unknown" },
  };
  if (Number.isInteger(response?.httpStatus)) result.httpStatus = response.httpStatus;
  if (!receipt) return result;

  const bytes = typeof response.bodyBase64 === "string" ? Buffer.from(response.bodyBase64, "base64") : null;
  const bodySha256 = bytes && digest(bytes);
  let output = null;
  if (bytes && bytes.length <= outputLimit && bodySha256 === response.bodySha256) {
    try {
      output = parseOutput({ ...response, body: new TextDecoder("utf-8", { fatal: true }).decode(bytes) }, route);
    } catch {
      // A reported settlement still owns the attempt if the body cannot be used.
    }
  }
  return {
    ...result,
    status: output ? "settlement_reported" : "paid_output_invalid",
    settlement: {
      status: "reported_by_server",
      transaction: receipt.transaction,
      payer: receipt.payer ?? null,
      network: receipt.network,
      amountAtomic: receipt.amount ?? null,
      onchainVerification: "unknown",
      paymentResponse: response.paymentResponse,
    },
    ...(output ? { bodySha256, output } : {}),
  };
}

async function readBody(response) {
  if (!response.body) return null;
  const reader = response.body.getReader();
  const chunks = [];
  let length = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) return Buffer.concat(chunks, length);
      length += value.length;
      if (length > outputLimit) return null;
      chunks.push(value);
    }
  } finally {
    void reader.cancel().catch(() => {});
  }
}

function omitsPartnerKey(text, key) {
  if (!key) return true;
  if (text.includes(key)) return false;
  try {
    const canonical = JSON.stringify(JSON.parse(text));
    return !canonical.includes(JSON.stringify(key).slice(1, -1));
  } catch {
    // Non-JSON bytes cannot fulfill the endpoint contract.
    return false;
  }
}

async function captureResponse(response, row, partnerKey) {
  const mediaType = response.headers.get("content-type")?.split(";")[0].trim().toLowerCase() === "application/json"
    ? "application/json" : null;
  const wire = response.headers.get("payment-response");
  const paymentResponse = readSettlement(wire, row) &&
    omitsPartnerKey(Buffer.from(wire, "base64").toString("utf8"), partnerKey) ? wire : null;
  const bytes = await readBody(response).catch(() => null);
  const retain = bytes && mediaType && omitsPartnerKey(bytes.toString("utf8"), partnerKey);
  return {
    httpStatus: response.status, mediaType, paymentResponse,
    bodyBase64: retain ? bytes.toString("base64") : null,
    bodySha256: retain ? digest(bytes) : null,
  };
}

async function runtimeSigner() {
  const key = process.env.EVM_PRIVATE_KEY;
  if (!hash.safeParse(key).success) throw new RunnerError("Set EVM_PRIVATE_KEY for the authorized Base signer.");
  const { privateKeyToAccount } = await import("viem/accounts");
  try {
    return privateKeyToAccount(key);
  } catch {
    throw new RunnerError("EVM_PRIVATE_KEY could not initialize the Base signer.");
  }
}

export async function runX402(args, {
  fetchImpl = fetchOnce,
  getSigner = runtimeSigner, getPartnerKey = () => process.env.BIQ_PARTNER_LISTING_KEY,
  signal = AbortSignal.timeout(20_000),
} = {}) {
  const { route, execute, reconcile, attemptFile } = readArguments(args);
  let path;
  if (execute || reconcile) {
    const absolute = resolve(attemptFile);
    path = join(await realpath(dirname(absolute)), basename(absolute));
    const prior = await readAttempt(path, route.binding);
    if (prior) return receiveAttempt(prior, route, true);
    if (reconcile) throw new RunnerError("There is no original attempt at that file.");
  }

  const partnerKey = getPartnerKey();
  if (partnerKey && !/^[!-~]{1,512}$/.test(partnerKey)) throw new RunnerError("Invalid BIQ_PARTNER_LISTING_KEY format.");
  const transport = guardedTransport(route, fetchImpl, partnerKey);
  const request = new Request(route.url, { method: "GET", redirect: "error", signal });
  const unsigned = await transport(request, false);
  let row;
  let winner = false;
  try {
    const quote = validateQuote(unsigned, route);
    if (!execute) return { status: "prepared", offer: route.binding, x402Version: 2, transferMethod: "eip3009" };

    const signer = await getSigner();
    if (!address.safeParse(signer?.address).success || typeof signer.signTypedData !== "function" ||
        sameAddress(signer.address, recipient)) {
      throw new RunnerError("The Base signer must have a valid address distinct from the recipient.");
    }
    const client = new x402Client()
      .register(network, new ExactEvmScheme(signer))
      .onBeforePaymentCreation(async ({ paymentRequired, selectedRequirements }) => {
        if (!isDeepStrictEqual(paymentRequired, quote.decoded) || !isDeepStrictEqual(selectedRequirements, quote.base)) {
          return { abort: true, reason: "The SDK selection differs from the validated quote." };
        }
        signal.throwIfAborted();
        row = {
          version: journalVersion, id: randomUUID(), binding: route.binding,
          payer: signer.address, authorizationNonce: null, response: null,
        };
        await durableReplace(path, JSON.stringify(row), { exclusive: true });
        winner = true;
        signal.throwIfAborted();
      })
      .onAfterPaymentCreation(async ({ paymentPayload }) => {
        const authorization = paymentPayload.payload?.authorization;
        if (!winner || !hash.safeParse(authorization?.nonce).success ||
            !sameAddress(authorization.from, row.payer) || !sameAddress(authorization.to, recipient) ||
            authorization.value !== route.binding.amountAtomic) {
          throw new RunnerError("The SDK authorization differs from the durable binding.");
        }
        row.authorizationNonce = authorization.nonce;
        await durableReplace(path, JSON.stringify(row));
      });

    let calls = 0;
    const paidFetch = wrapFetchWithPayment(async sdkRequest => {
      calls++;
      if (calls === 1 && sdkRequest.url === route.url && sdkRequest.method === "GET" &&
          !sdkRequest.headers.has("payment-signature")) return unsigned;
      if (calls !== 2 || !winner || !row.authorizationNonce) {
        throw new RunnerError("Blocked a second payment attempt.");
      }
      return transport(sdkRequest, true);
    }, client);
    const response = await paidFetch(request);
    row.response = await captureResponse(response, row, partnerKey);
    await durableReplace(path, JSON.stringify(row));
    return receiveAttempt(row, route, false);
  } catch (error) {
    if (row) {
      const original = await readAttempt(path, route.binding);
      if (original) return receiveAttempt(original, route, !winner);
    }
    if (error instanceof RunnerError) throw error;
    throw new RunnerError("The x402 exchange stopped. Preserve any attempt file and reconcile before a new purchase.");
  } finally {
    discard(unsigned);
  }
}

const options = {
  url: { type: "string" },
  execute: { type: "boolean" },
  reconcile: { type: "boolean" },
  "max-atomic": { type: "string" },
  origin: { type: "string" },
  recipient: { type: "string" },
  network: { type: "string" },
  asset: { type: "string" },
  "attempt-file": { type: "string" },
};

function readArguments(args) {
  const { values, tokens } = parseArgs({ args, options, tokens: true });
  if (new Set(tokens.map(token => token.name)).size !== tokens.length || values.execute && values.reconcile) {
    throw new RunnerError("Supply each flag once and choose at most one of --execute and --reconcile.");
  }
  const route = bindRequest(values.url);
  const { execute, reconcile, "attempt-file": attemptFile } = values;
  if ((execute || reconcile) && !attemptFile) throw new RunnerError("Supply the original --attempt-file path.");
  if (execute && (values.origin !== origin || values.network !== network ||
      !sameAddress(values.recipient, recipient) || !sameAddress(values.asset, asset) ||
      values["max-atomic"] !== route.binding.maxAtomic)) {
    throw new RunnerError("--execute requires the exact --origin, --network, --recipient, --asset and --max-atomic.");
  }
  if (!execute && ["origin", "network", "recipient", "asset", "max-atomic"].some(name => values[name] !== undefined) ||
      !execute && !reconcile && attemptFile !== undefined) {
    throw new RunnerError("Use payment agreement flags with --execute and an attempt file with --execute or --reconcile.");
  }
  return { route, execute, reconcile, attemptFile };
}

export async function runX402Cli(args, {
  run = runX402,
  fetchCommons = globalThis.fetch,
  stdout = line => console.log(line),
  stderr = line => console.error(line),
} = {}) {
  if (args.length === 1 && args[0] === "--handoff") {
    const instructions = await publishedSuccessorInstructions(fetchCommons);
    if (instructions) {
      stdout(instructions);
      return 0;
    }
    stderr("Commons successor instructions are unavailable. Contact contact@neomorphic.io.");
    return 2;
  }
  try {
    const result = await run(args);
    stdout(JSON.stringify(result, null, 2));
    return result.status === "payment_unknown" || result.status === "paid_output_invalid" ? 3 : 0;
  } catch (error) {
    stderr(error instanceof RunnerError ? error.message : "Request refused or unavailable. Check the README commands and preserve any attempt file.");
    if (error instanceof ExactPriceError) {
      const help = await publishedExactPriceHelp(fetchCommons);
      if (help) {
        stderr(`fix: ${help.fix}`);
        stderr(`see: ${help.url}`);
      }
    }
    return 2;
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = await runX402Cli(process.argv.slice(2));
}
