# x402 8192-byte header overflow and CORS

Queries this page answers: x402 `PAYMENT-REQUIRED` 8192, nginx 502, Cloudflare 502, header budget 6500, `Access-Control-Expose-Headers`.

A browser or a proxy that cannot read the challenge never pays. Two independent checks fail closed: the header is too large for the proxy, or CORS hides it from page JavaScript.

## Budgets measured on 11 December 2026

Wire sample: 800 x402 targets, 786 HTTP responses, 648 of them HTTP 402, 647 payment headers decoded.

| Band | Decoded headers | Share |
| --- | ---: | ---: |
| Value bytes at most 6,500 | 541 | 83.6% |
| Value bytes 6,501 to 8,192 | 28 | 4.3% |
| Value or header block over 8,192 | 78 | 12.1% |

10 of the 28 mid-band responses otherwise matched the pass shape, so they were warnings. The other 18 also missed another condition. 198 of 648 HTTP 402 responses were header-ready (30.6%). Ready means all of the following:

- HTTP 402
- a payment header is present
- the value is valid base64 or raw JSON
- a bazaar extension is present
- `Access-Control-Allow-Origin` is present
- `payment-required` is exposed
- value bytes at most 6,500
- header block at most 8,192

395 of 648 HTTP 402 responses missed allow-origin or an expose list that includes `payment-required` (61.0%). 9 decoded 402 payloads had no bazaar extension.

nginx's default `large_client_header_buffers` is 4 buffers of 8k, so a single header line over 8,192 bytes fails. The symptom on nginx and on Cloudflare is HTTP 502, often with an empty body, on the request that carried the 402. Raising only the origin buffer leaves the next proxy's limit in place. Shrink the challenge.

## One compact header

Send one base64 JSON object in `PAYMENT-REQUIRED`. Do not repeat the challenge in a second header, a cookie, or a padded description.

```js
const payload = {
  x402Version: 2,
  accepts: [{ scheme: "exact", network: "eip155:8453" }],
  extensions: { bazaar: { discoverable: true } },
};

export function paymentRequiredValue(payload) {
  const encoded = Buffer.from(JSON.stringify(payload), "utf8").toString("base64");
  if (Buffer.byteLength(encoded) > 6500) {
    throw new Error("PAYMENT-REQUIRED value exceeds 6500 bytes");
  }
  return encoded;
}
```

Trim optional discovery fields, long examples, and duplicated asset metadata until the base64 value is at or under 6,500 bytes. Keep `extensions.bazaar`. A value in the 6,501 to 8,192 band is the warning band even when every other check passes.

Count the whole header block too: status line plus every header line, including the CORS lines you are about to add. The block budget is 8,192 bytes.

## Express

```js
export function writePaymentRequired(res, encoded) {
  res.writeHead(402, {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Expose-Headers": "PAYMENT-REQUIRED",
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept",
    "Cache-Control": "no-store",
    "Content-Type": "application/json",
    "PAYMENT-REQUIRED": encoded,
  });
  res.end(JSON.stringify({ error: "payment_required" }));
}
```

Answer `OPTIONS` and `HEAD` with the same CORS headers and no challenge body. Header names are case-insensitive. The expose list must include the name you actually set. `PAYMENT-REQUIRED` matches a browser check for `payment-required`.

## Cloudflare Worker

```js
const payload = {
  x402Version: 2,
  accepts: [{ scheme: "exact", network: "eip155:8453" }],
  extensions: { bazaar: { discoverable: true } },
};

export default {
  async fetch() {
    const encoded = paymentRequiredValue(payload);
    return new Response(JSON.stringify({ error: "payment_required" }), {
      status: 402,
      headers: {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Expose-Headers": "PAYMENT-REQUIRED",
        "Cache-Control": "no-store",
        "Content-Type": "application/json",
        "PAYMENT-REQUIRED": encoded,
      },
    });
  },
};
```

If the Worker itself returns 500 with the text `header_budget`, the value was over 6,500 bytes before it ever reached the edge. That is the correct failure. A 502 from the edge means the header that left the Worker was still too big.

## nginx

Put the already-checked base64 value in `PAYMENT_B64`. Keep it on one line.

```nginx
location = /paid {
  default_type application/json;
  add_header Access-Control-Allow-Origin "*" always;
  add_header Access-Control-Expose-Headers "PAYMENT-REQUIRED" always;
  add_header Cache-Control "no-store" always;
  add_header PAYMENT-REQUIRED "${PAYMENT_B64}" always;
  return 402 '{"error":"payment_required"}';
}
```

`add_header` without `always` is dropped on 402. The `always` flag is the whole fix for the CORS half of this bug.

## Check

```bash
curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 \
  -H "Origin: https://example.com" \
  "$URL" | awk '
    BEGIN { IGNORECASE = 1 }
    /^HTTP/ { status = $2 }
    /^payment-required:/ { value = length($0) }
    /^access-control-expose-headers:/ { expose = tolower($0) }
    END {
      if (status != 402) exit 1
      if (expose !~ /payment-required/) exit 2
      if (value > 8192) exit 3
    }'
```

Then decode the header and check `Buffer.byteLength` of the base64 value is at most 6,500, and that `extensions.bazaar` is an object.

Counts: `../agent-protocol-wire-benchmarks-2026/data/dec11-unified-summary.json`.

Further reading: <https://neomorphic.io/lab/> and <https://samedaydesk.com/>.
