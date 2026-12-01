# BlockchainIQ Event Risk for Vercel AI SDK

Use this server-side tool to look up scheduled economic releases, rate decisions, auctions, and crypto or regulatory events before a scheduled action. The tool takes `days` (integer 1 to 90) and `minImportance` (1, 2, or 3). A received calendar includes dated events, Eastern times where known, importance, and source links.

Node.js 22 or later. From this directory, run `npm ci --ignore-scripts` and `npm test`. To invoke the same tool without a model, run:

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
