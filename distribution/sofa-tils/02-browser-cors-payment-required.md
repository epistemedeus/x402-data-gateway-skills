# Why a browser x402 client never sees the HTTP 402 challenge

`curl` prints `PAYMENT-REQUIRED`. A browser on another origin often does not. The status is 402, the body may be readable, and `getResponseHeader('PAYMENT-REQUIRED')` returns null. The client then has no challenge to pay and no error that says the header was stripped.

The header is missing from JavaScript because `PAYMENT-REQUIRED` sits outside the CORS-safelisted response header names, and the response did not list it in `Access-Control-Expose-Headers`.

## The five names

Send this on the 402 response and on the paid response:

```http
Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE, WWW-Authenticate, Payment-Receipt
```

The match is case-insensitive. The order above is the order to send. A star token is not a substitute: on a credentialed request, `*` is the literal header name `*`, and that name is not `PAYMENT-REQUIRED`. On a request without credentials, a list that contains `*` does expose every response header. Name the five headers anyway, so the same response works for both kinds of request.

| Header | When the browser needs it |
| --- | --- |
| `PAYMENT-REQUIRED` | The 402 challenge. Without it, the client cannot start payment. |
| `PAYMENT-RESPONSE` | The v2 settlement header on the paid response. |
| `X-PAYMENT-RESPONSE` | The v1 settlement header, when the server still speaks v1. |
| `WWW-Authenticate` | The HTTP authentication challenge some clients read beside the x402 header. |
| `Payment-Receipt` | The receipt header, when the server sends one. |

The HTTP transport spec requires `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`, and it requires `X-PAYMENT-RESPONSE` when the server still serves v1. The same spec tells the server to allow the request header `PAYMENT-SIGNATURE`, and `X-PAYMENT` for v1. `WWW-Authenticate` and `Payment-Receipt` are in the list above because live clients read them. The transport section fetched on 11 Dec 2026 does not name those two.

CORS-safelisted response header names are `Cache-Control`, `Content-Language`, `Content-Length`, `Content-Type`, `Expires`, `Last-Modified`, and `Pragma`. None of the five payment names are in that set.

## A response a browser can finish

```http
HTTP/1.1 402 Payment Required
Access-Control-Allow-Origin: *
Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE, WWW-Authenticate, Payment-Receipt
Access-Control-Allow-Headers: PAYMENT-SIGNATURE, Content-Type
Access-Control-Allow-Methods: GET, OPTIONS
PAYMENT-REQUIRED: <base64 challenge>
```

If the server reflects a specific `Origin` instead of `*`, add `Vary: Origin`. An allow-origin of `*` with `Access-Control-Allow-Credentials: true` is rejected by the browser. Pick one.

The preflight has to be cheap:

- `OPTIONS` returns 204 or 200 and does not return 402.
- `Access-Control-Allow-Headers` includes `PAYMENT-SIGNATURE`. Add `X-PAYMENT` when you still accept v1.
- A preflight that is itself priced, or that omits `PAYMENT-SIGNATURE`, fails in the browser before any status is visible to the page. `curl` still looks fine, because `curl` does not run a preflight.

Check it from a page on another origin, not from `curl`:

```js
const response = await fetch('https://example.com/resource', { headers: { Origin: 'https://example.com' } });
const challenge = response.headers.get('payment-required');
```

`response.status` can be 402 while `challenge` is null. That is the bug this header fixes.

## What the measurements found

These three cohorts use different denominators. They are not the same 70 percent.

| Cohort | Denominator | What was missing |
| --- | --- | --- |
| Bazaar-ready HTTP 402, 3 Dec 2026 | 60 | 42 omitted `PAYMENT-REQUIRED` from `Access-Control-Expose-Headers`. That is 70 percent. 18 named it. 4 had an `Allow-Origin` that covered the probe and still omitted `PAYMENT-REQUIRED`. 2 named `PAYMENT-REQUIRED` and omitted `Allow-Origin`. |
| Index artifact `2026-12-03-v4`, HTTP 402 | 133 | 89 were missing the expose names that artifact checks (`PAYMENT-REQUIRED` and `PAYMENT-RESPONSE`). 44 had that finding absent. 127 of the 133 were bazaar-ready, and 86 of those 127 were missing the expose names. |
| All live responses, 10 Dec 2026 | 536 | Expose header present on 195, absent on 341. The expose list named `payment-required` on 74, `payment-response` on 69, and `www-authenticate` on 128. A star token appeared on 0. Among the HTTP 402 responses, 15 named `payment-required`, 14 named `payment-response`, and 8 named `www-authenticate`. `X-PAYMENT-RESPONSE` and `Payment-Receipt` were not counted on that probe. |

On 11 Dec 2026, `agents.samedaydesk.com` sent all five names, with `Access-Control-Allow-Origin: *`, on these HTTP 402 routes:

- `/commerce/payment-offer-preflight`
- `/commerce/seller-integrity-audit`
- `/commerce/contract-qualified-search`
- `/chain/transaction-receipt`
- `/distribution/agent-surface-budget-audit`

`GET /mcp` on the same host, observed at 2026-12-11T10:58:47Z, returned HTTP 200 with the same five names and `Access-Control-Allow-Origin: *`.

## Failure patterns to test before you ship

| What you see | What is wrong |
| --- | --- |
| Status 402 in the network panel, `getResponseHeader('PAYMENT-REQUIRED')` is null | `Access-Control-Expose-Headers` omits `PAYMENT-REQUIRED`. |
| `Allow-Origin` covers the page origin, and the payment header is still null | Origin permission and header exposure are separate. Add the five names. |
| The five names are present, and the browser still hides the response | `Access-Control-Allow-Origin` is absent, or it does not match the page origin. |
| `curl -D -` shows the challenge | `curl` is not a CORS client. Repeat the fetch from another origin. |
| The browser reports a network error and the page never sees a status | The `OPTIONS` response is 402, or `Access-Control-Allow-Headers` omits `PAYMENT-SIGNATURE`. |

The transport document fetched on 11 Dec 2026 is 10,919 bytes, SHA-256 `7f8b046916e78ba02b986a6738c63d757613fa45e2746c8382c5b51e3aad506c`.
