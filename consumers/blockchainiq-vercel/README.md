# BlockchainIQ x402 consumer for Vercel AI SDK

## Run a paid API call

Use Node.js 22 or later. Market Brief costs 10,000 atomic Base USDC units ($0.01). Event Risk costs 50,000 atomic units ($0.05). Your funded Base USDC wallet is enough to use either endpoint. [BlockchainIQ catalog](https://www.blockchainiq.co/api/x402/v1)

```sh
git clone https://github.com/epistemedeus/x402-data-gateway-skills.git
cd x402-data-gateway-skills/consumers/blockchainiq-vercel
npm ci --ignore-scripts
npm test

node run-x402.mjs --url 'https://www.blockchainiq.co/api/x402/v1/brief'
node run-x402.mjs --url 'https://www.blockchainiq.co/api/x402/v1/event-risk?days=7&minImportance=2'
```

The last two commands read and validate unsigned quotes. For a purchase, supply your authorized signer via `EVM_PRIVATE_KEY` in the process environment and run one command below. Keep the attempt file in an existing directory you control on a local filesystem. Reuse its path for the same purchase.

```sh
node run-x402.mjs --execute \
  --url 'https://www.blockchainiq.co/api/x402/v1/brief' \
  --origin 'https://www.blockchainiq.co' --network 'eip155:8453' \
  --asset '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913' \
  --recipient '0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e' --max-atomic 10000 \
  --attempt-file "$HOME/.blockchainiq-brief-attempt.json"

node run-x402.mjs --execute \
  --url 'https://www.blockchainiq.co/api/x402/v1/event-risk?days=7&minImportance=2' \
  --origin 'https://www.blockchainiq.co' --network 'eip155:8453' \
  --asset '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913' \
  --recipient '0x617dA9383fbA67e86137BC4924b8b7E400fB7C9e' --max-atomic 50000 \
  --attempt-file "$HOME/.blockchainiq-event-risk-attempt.json"
```

Event Risk also accepts the bare endpoint (defaults to 7 days and minimum importance 1) or both query fields in the shown order. An existing listing partner can optionally supply `BIQ_PARTNER_LISTING_KEY` in the environment. The `x-biq-partner-key` header goes only to the exact requested BlockchainIQ URL.

`settlement_reported` includes the server's `PAYMENT-RESPONSE`, transaction hash, validated endpoint data, and SHA-256 of the response bytes. Check the Base transaction independently to confirm settlement. The attempt file retains the receipt and body together. Both `payment_unknown` and `paid_output_invalid` exit with code 3 and hold the original attempt. An HTTP 200 alone leaves payment unknown.

Read the original attempt without a network request or signer. Use the same URL and file for Event Risk as well.

```sh
node run-x402.mjs --reconcile \
  --url 'https://www.blockchainiq.co/api/x402/v1/brief' \
  --attempt-file "$HOME/.blockchainiq-brief-attempt.json"
```

For an unknown outcome, use the stored payer, authorization nonce when available, and exact payment terms to reconcile with the merchant or Base transaction evidence. Preserve that file while reconciling. Re-running the purchase command reads the same attempt and sends no payment.

The runner uses `@x402/fetch`, `@x402/core`, and `@x402/evm` 2.33.0. [Official x402 fetch example at the matching release](https://github.com/x402-foundation/x402/blob/60d769393d3814b1f588325dcd8d3422411de9ff/examples/typescript/clients/fetch/index.ts)

## Verify an exact price before signing

From the installed consumer directory, run the standalone [inert SDK demo](./exact-amount-demo.mjs).

```sh
node exact-amount-demo.mjs
```

The caller agrees to 10,000 atomic USDC for a specific GET, rail, asset and recipient before the exchange. A 100,000 atomic quote fits the 1,000,000 atomic cap. The SDK selects it, then the caller's `onBeforePaymentCreation` hook refuses it with zero signer calls. An unchanged quote reaches one instrumented signer call and stops inside the inert transport. This caller pattern binds price before signing. Server settlement and settle-once guarantees are outside the demo. [Upstream x402 issue #3866](https://github.com/x402-foundation/x402/issues/3866)

On an exact-price refusal, the CLI prints the original error and adds the fix and canonical URL if the matching public Commons record is available. `node run-x402.mjs --handoff` reads the published successor-note instructions when available and prints their URL. It performs no note write. Commons help carries no seller inputs or credentials. Contact `contact@neomorphic.io` for help.

## Vercel AI SDK Event Risk tool

Use this server-side tool to look up scheduled economic releases, rate decisions, auctions, and crypto or regulatory events before a scheduled action. The tool takes `days` (integer 1 to 90) and `minImportance` (1, 2, or 3). A received calendar includes dated events, Eastern times where known, importance, and source links.

To invoke the tool without a model, use this from the consumer directory.

```js
import { createEventRiskTool } from "./event-risk.mjs";

const eventRisk = createEventRiskTool();
console.log(await eventRisk.execute({ days: 7, minImportance: 2 }));
// Register as tools: { eventRisk } in an AI SDK app.
```

The default invocation returns `consent_required` with an unsigned offer. It checks the exact GET URL, one Base USDC exact offer, the pinned recipient, and a ceiling of 50,000 atomic USDC units ($0.05). The host can lower the ceiling with `maxAtomic`. See the [catalog](https://www.blockchainiq.co/api/x402/v1), [AI SDK tool API](https://ai-sdk.dev/docs/reference/ai-sdk-core/tool), and [official x402 client example](https://github.com/x402-foundation/x402/tree/main/examples/typescript/clients/fetch). AI SDK and x402 are Apache-2.0, and Zod is MIT. [AI SDK license](https://github.com/vercel/ai/blob/main/LICENSE) · [x402 license](https://github.com/x402-foundation/x402/blob/main/LICENSE) · [Zod license](https://github.com/colinhacks/zod/blob/main/LICENSE)

## Connect an existing authorized buyer

The host supplies the existing buyer’s `original` reference (`url`, `amountAtomic`, `purposeId`, `intentId`, and `bindingId`), a consent callback that returns exactly `true` for the quoted terms, and an explicitly authorized signer capability as `executeAuthorized`. Derive `bindingId` using the buyer’s `authorizationBindingId` with the verified signed authorization, payer, exact request, terms, and output-contract digest used by `paid-resource.mjs`. Use the same existing execution-state directory. The public `eventRiskCalendar` schema can be exported with `z.toJSONSchema(eventRiskCalendar, { io: "input" })` for the buyer’s JSON output contract.

```js
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { createBuyerReceiver, createEventRiskTool } from "./event-risk.mjs";

// durable and the remaining values come from the host's existing buyer setup.
const eventRisk = createEventRiskTool({
  timeoutMs: 60_000,
  payment: {
    original,
    receiveOriginal: createBuyerReceiver({ durable, stateDirectory }),
    requestConsent: approveExactOffer,
    executeAuthorized: (offer, { signal }) =>
      promisify(execFile)(process.execPath, [
        buyerPaidResourcePath, "--execute", "--method", "GET", "--url", offer.url,
        "--expected-amount-atomic", offer.amountAtomic, "--max-atomic", offer.amountAtomic,
        "--expected-recipient", offer.recipient, "--daily-cap-atomic", dailyCapAtomic,
        "--purpose-id", original.purposeId, "--intent-id", original.intentId,
        "--route-lock", routeLock, "--authorization", authorizationFile,
        "--authorization-public-key", authorizationPublicKey, "--output-schema-file", outputSchemaFile,
        "--buyer-address", buyerAddress, "--wallet", walletFile,
        "--receipts", receiptsFile, "--execution-state-dir", stateDirectory,
      ], { signal }),
  },
});
```

Here `durable` is the existing buyer’s `durable-execution.mjs` module. The buyer owns pre-send admission, signing, settlement, and receipt/body retention. On `payment_unknown`, keep the original binding and use the buyer’s `--reconcile-execution` command with the same journal and state directory. A later tool call reads that original binding. Only a reconciled receipt and a valid retained calendar produce `ok`.

## Qualification on December 1, 2026

The public catalog returned HTTP 200 with 60 resources. The [free Bitcoin sample](https://www.blockchainiq.co/api/x402/v1/sample) returned HTTP 200 with 608,030 transactions and 576,719 active addresses for November 29 UTC. The [unsigned Event Risk GET](https://www.blockchainiq.co/api/x402/v1/event-risk?days=7&minImportance=2) returned HTTP 402 with a Base USDC offer for 50,000 atomic units, which the installed tool validated.

The Node suite runs Vercel tool invocations with a mock model and exercises successful delivery and original-attempt recovery with synthetic fixtures. Funded qualification requires an authorized payer to settle the exact GET, receive an independently reconciled receipt, and validate the returned calendar through the buyer.
