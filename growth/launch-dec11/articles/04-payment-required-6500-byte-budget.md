---
title: Keep PAYMENT-REQUIRED at or under 6,500 bytes
published: false
tags: http, nginx, api, webdev
canonical_url: https://github.com/epistemedeus/x402-data-gateway-skills/tree/b2d490368bfc2eda4dbb7f785f776f20c668924f/packages/agent-rail-kit
---

# Keep PAYMENT-REQUIRED at or under 6,500 bytes

Of 647 x402 payment headers we decoded on Friday, Dec 11, 2026:

| Value size | Count | Share of 647 |
| --- | ---: | ---: |
| at or under 6,500 bytes | 541 | 83.6% |
| 6,501 through 8,192 bytes | 28 | 4.3% |
| over 8,192 value bytes, or header block over 8,192 | 78 | 12.1% |

The probe window was 4:36:22 AM to 4:38:16 AM Pacific. 648 of 786 x402 HTTP responses were 402. 198 of those 402s were header-ready (30.6%). 395 of 648 missed `Access-Control-Allow-Origin` or an expose list containing `payment-required` (61.0%). 9 decoded payloads had no `extensions.bazaar`.

The 10 warnings in the census are the targets in the 6,501 to 8,192 band that otherwise match the pass shape. The other 18 in that band miss a second condition and are fails. Both groups carry `x402_header_over_6500`.

## Why 8,192 and why 6,500

The header block is the status line plus every `Name: value` line plus the blank line, counted the way the probe counts it:

```js
let total = Buffer.byteLength(`HTTP/${httpVersion} ${statusCode} ${statusMessage}\r\n`);
for (let i = 0; i < rawHeaders.length; i += 2) {
  total += Buffer.byteLength(`${rawHeaders[i]}: ${rawHeaders[i + 1]}\r\n`);
}
total += 2;
```

nginx's `proxy_buffer_size` has to hold the upstream response headers. The usual compiled default is 4k or 8k. When the block does not fit, nginx does not pass the upstream response on, and the client sees 502. The census does not count those 502s. It counts the byte budget that trips the proxy, and it fails the probe at 8,192.

6,500 is the pass line for the `PAYMENT-REQUIRED` field value, under the 8,192 block ceiling, with room for the status line and the CORS headers. 6,501 through 8,192 is a warning when every other x402 check passes.

A ready header has all of these:

- HTTP 402
- one `PAYMENT-REQUIRED` value, base64 JSON or raw JSON that starts with `{`
- `extensions.bazaar` present
- `Access-Control-Allow-Origin` present
- `Access-Control-Expose-Headers` contains the token `payment-required` after lowercasing
- value bytes <= 6,500
- header block <= 8,192

## The compact challenge

This is the body the census patch base64-encodes. Replace the network with the chain you actually settle on. Add the payee and amount your route requires, then re-measure the value bytes. The sample below has neither a payee nor an amount, which is why it is small.

```json
{
  "x402Version": 2,
  "accepts": [{ "scheme": "exact", "network": "eip155:8453" }],
  "extensions": { "bazaar": { "discoverable": true } }
}
```

Express, from the overflow patch. `btoa` is the global in Node 22.

```js
const payload = {
  x402Version: 2,
  accepts: [{ scheme: "exact", network: "eip155:8453" }],
  extensions: { bazaar: { discoverable: true } },
};
const encoded = btoa(JSON.stringify(payload));
if (new TextEncoder().encode(encoded).length > 6500) {
  throw new Error("header_budget");
}

const headers = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Expose-Headers": "PAYMENT-REQUIRED",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Accept",
  "Cache-Control": "no-store",
  "Content-Type": "application/json",
  "PAYMENT-REQUIRED": encoded,
};
```

nginx, same patch:

```nginx
location = /paid {
  default_type application/json;
  add_header Access-Control-Allow-Origin "*" always;
  add_header Access-Control-Expose-Headers "PAYMENT-REQUIRED" always;
  add_header Cache-Control "no-store" always;
  add_header PAYMENT-REQUIRED "eyJ4NDAyVmVyc2lvbiI6MiwiYWNjZXB0cyI6W3sic2NoZW1lIjoiZXhhY3QiLCJuZXR3b3JrIjoiZWlwMTU1Ojg0NTMifV0sImV4dGVuc2lvbnMiOnsiYmF6YWFyIjp7ImRpc2NvdmVyYWJsZSI6dHJ1ZX19fQ==" always;
  return 402 '{"error":"payment_required"}';
}
```

Measure the live header block before you raise `proxy_buffer_size`. A bigger buffer hides the budget break from nginx and still fails any client that enforces 6,500.

```bash
curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 "$TARGET"
```

Count the `PAYMENT-REQUIRED` value bytes, not the whole response. Decode and check `extensions.bazaar`. Confirm the expose list. A second copy of the challenge in `WWW-Authenticate` or in the body is how the block crosses 8,192 while the JSON still "looks small".

## agent-rail-kit

`agent-rail-kit` (tree `b2d490368bfc2eda4dbb7f785f776f20c668924f`) refuses to emit the header. `buildX402Challenge` throws `RailBudgetError` when the value is over 6,500 bytes or the estimated HTTP/1 header block is 8,192 bytes or larger. The stock challenge is checked when the module loads. The test walks 100 price and route combinations. Each one keeps `PAYMENT-REQUIRED` at or under 6,500 bytes and the header block under 8,192.

```js
import { createFetchHandler } from "agent-rail-kit";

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

The example `payTo` is the package sample, 20 bytes of `0x11`. Use your own account. The unpaid route returns HTTP 402 with:

- `PAYMENT-REQUIRED`, base64 JSON, `x402Version` 2, `extensions.bazaar`
- `WWW-Authenticate: Payment` for the Tempo offer (`amount`, `currency`, `intent`, `method`)
- `Access-Control-Allow-Origin: *`
- `Access-Control-Expose-Headers` listing `PAYMENT-REQUIRED`, `WWW-Authenticate`, `Payment-Receipt`, `ETag`, and `X-ERC8004-Response-Hash`

Discovery paths are free and answer GET, HEAD, and OPTIONS: `/.well-known/ai-catalog.json` at `specVersion` `0.9`, `/mcp/server-card` with no `specVersion`, the legacy card path, `/.well-known/agent-registration.json`, `/.well-known/agent-card.json`, and `/openapi.json` (OpenAPI 3.1 with `x-payment-info.offers`).

Zero runtime dependencies. Node 22, or any runtime with the standard Fetch API. Cloudflare Workers and Vercel Edge import `createFetchHandler` directly. The Node HTTP server is `agent-rail-kit/node` so an edge bundle does not pull in `node:http`.

```bash
git clone https://github.com/epistemedeus/x402-data-gateway-skills.git
cd x402-data-gateway-skills
git checkout b2d490368bfc2eda4dbb7f785f776f20c668924f
cd packages/agent-rail-kit
node --test test/*.test.mjs
```

The doctor prints the same patch for `x402_header_overflow_8192` and `x402_header_over_6500`:

```bash
node bin/wire-conformance-doctor.mjs patch \
  --framework nginx \
  --codes x402_header_overflow_8192,cors_missing_payment_required
```

Doctor tree: `4303326618ddee47e0bef38468d51fa0a00d4f98`.

SameDayDesk, "One line for your customers' AI", $249: https://buy.stripe.com/9B6bJ2gwyaHJ899h2WeZ20I

The live gateway is https://agents.samedaydesk.com/mcp. OpenAPI 3.1.0, title "SameDayDesk machine commerce gateway", version 1.23.55, 46 paths: https://agents.samedaydesk.com/openapi.json

contact@neomorphic.io
