# Agent Rail Kit

Zero-dependency middleware for paid agent APIs. One package serves SEP-2127 discovery, a compact x402 challenge, a Tempo payment offer, and zero-PII attribution guards.

Contact: contact@neomorphic.io.

## Install

The package has no runtime dependencies. Use Node 22 or newer, or any runtime with the standard Web Fetch API.

```js
import { createAgentRail, createFetchHandler } from "agent-rail-kit";
import { createNodeServer } from "agent-rail-kit/node";
```

`createFetchHandler` is plain Web JavaScript. Cloudflare Workers and Vercel Edge can import it directly. The Node HTTP server lives at `agent-rail-kit/node` so edge bundles do not pull in `node:http`.

## Wire a server

```js
const config = {
  origin: "https://example.com",
  displayName: "Example Agent",
  serverName: "example-agent",
  description: "Paid agent API.",
  payTo: "0x1111111111111111111111111111111111111111",
  routes: [{
    method: "GET",
    path: "/paid",
    amount: "1000",
    currency: "usd",
    description: "Read the resource",
  }],
};

export default { fetch: createFetchHandler(config) };
```

Express and Vercel Node handlers:

```js
import { createExpressMiddleware, createVercelHandler } from "agent-rail-kit";

app.use(createExpressMiddleware(config));
export default createVercelHandler(config);
```

Node:

```js
import { createNodeServer } from "agent-rail-kit/node";

createNodeServer(config).listen(8787);
```

## Discovery

These paths are free. Each supports `GET`, `HEAD`, and `OPTIONS`, a quoted SHA-256 `ETag`, `304` for `If-None-Match` (the exact tag or `*`), and `charset=utf-8`.

| Path | Body |
| --- | --- |
| `/.well-known/ai-catalog.json` | `specVersion` `0.9`, `host.displayName`, entries with `identifier`, `type`, and either `url` or `data` |
| `/mcp/server-card` | MCP server card. The card has no `specVersion` field. |
| `/.well-known/mcp/server-card.json` | The same server card. |
| `/.well-known/agent-registration.json` | `eip-8004#registration-v1`. `registrations` defaults to `[]`. |
| `/.well-known/agent-card.json` | A2A agent card. |
| `/openapi.json` | OpenAPI 3.1 with `x-payment-info.offers`. |

`X-ERC8004-Response-Hash` is the Ethereum Keccak-256 of the response bytes, prefixed with `0x`. Keccak uses the `0x01` domain byte, so it does not match NIST SHA3-256.

## Payments

An unpaid paid route returns HTTP 402. The response carries:

- `PAYMENT-REQUIRED`, base64 JSON, `x402Version` 2, with `extensions.bazaar`
- `WWW-Authenticate: Payment` for the Tempo offer (`amount`, `currency`, `intent`, `method`)
- `Access-Control-Allow-Origin: *`
- `Access-Control-Expose-Headers` listing `PAYMENT-REQUIRED`, `WWW-Authenticate`, `Payment-Receipt`, `ETag`, and `X-ERC8004-Response-Hash`

`buildX402Challenge` refuses to emit a header when the `PAYMENT-REQUIRED` value is above 6500 bytes or the estimated HTTP/1 header block is 8192 bytes or larger. It throws `RailBudgetError` instead. The stock challenge is checked when the module loads.

OpenAPI offers use `amount`, `currency`, `description`, `intent`, and `method`.

## Attribution

Stripe metadata is limited to the allowlisted `attr_*` keys plus `hop`, `ref`, `journey_id`, `brand`, `stage`, and `channel`. Seventeen forbidden names are rejected after case and `_` / `-` folding, including nested values and arrays. Allowlisted values are NFKC-folded and rejected when they contain `@`, an IPv4 address, or `0x` plus 40 hex digits.

`applyStripeCheckoutAttribution` shallow-merges those keys onto the Stripe maps the Checkout mode owns: session `metadata`, `payment_intent_data.metadata`, `subscription_data.metadata`, and `invoice_creation.invoice_data.metadata`. Operational keys already on those maps stay in place.

An unpaid 402 quote is `isReceipt: false`. `isQaRequest` reads the QA header. A value of `1` stores the row in the `qa` partition, and `buyerMetrics` stays false. `falseEdgesAdmitted` stays 0.

Directory JWKs and Ed25519 thumbprints reject the private fields `d`, `p`, `q`, `dp`, `dq`, `qi`, `oth`, and `k`. Signature-agent directory fetches use `redirect: "error"`.

## License

MIT. Contact contact@neomorphic.io.
