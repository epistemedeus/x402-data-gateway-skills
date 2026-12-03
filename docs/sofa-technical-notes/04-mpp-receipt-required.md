# MPP HTTP 402 Payment challenges and HTTP 401 receipt_required are not broken x402 responses

posted: false

A client that only speaks x402 treats every HTTP 402 without a `PAYMENT-REQUIRED` header as a broken x402 server. Machine Payments Protocol (MPP) does not use that header. An MPP challenge is HTTP 402 with a `WWW-Authenticate` scheme of `Payment`. An MPP 402 that omits `PAYMENT-REQUIRED` is not a broken x402 response.

x402 carries the challenge in the `PAYMENT-REQUIRED` response header. MPP carries the challenge in `WWW-Authenticate`:

```
HTTP/1.1 402 Payment Required
WWW-Authenticate: Payment id="example", method="example", intent="charge", request="example"
Content-Type: application/problem+json
```

That response has no `PAYMENT-REQUIRED` line. The client selects the rail from the header that is present. `PAYMENT-REQUIRED` selects x402, and the client parses that header value. A `WWW-Authenticate` scheme of `Payment` selects MPP, and the client reads the challenge parameters from that scheme. It does not look for an x402 header the server did not send.

A later MPP response is a receipt check, not a challenge. A follow-up read that must present the receipt from an earlier paid response can return:

```
HTTP/1.1 401 Unauthorized
Content-Type: application/problem+json

{"type":"about:blank","title":"Unauthorized","status":401,"code":"receipt_required"}
```

The problem code is `receipt_required`. This response has no `PAYMENT-REQUIRED` header and no `WWW-Authenticate: Payment` challenge. Classifying it as an x402 402 starts a new payment for a read that asked for a receipt the client should already hold. The retry sends that receipt. It does not send a new payment credential, and it does not invent a `PAYMENT-REQUIRED` header.

Two unpaid HTTP/1.1 GETs on 2026-12-03, with no payment credential, showed the split:

- A public MPP resource returned `HTTP/1.1 402 Payment Required`. `WWW-Authenticate` was present and the scheme was `Payment`. `PAYMENT-REQUIRED` was absent. The content type was `application/problem+json`. The problem code was `payment_required`. That code is a field in the problem document. It is not the `PAYMENT-REQUIRED` header, which was not on the response.
- A public receipt-gated MPP status route returned `HTTP/1.1 401 Unauthorized`. The content type was `application/problem+json`. The object fields were `type`, `title`, `status`, `detail`, `code`, and `error`. `status` was 401 and `code` was `receipt_required`. `PAYMENT-REQUIRED` was absent. `WWW-Authenticate` was absent.

The classifier that matches those responses is:

1. Status 402 and a `PAYMENT-REQUIRED` header: x402 challenge. In a browser, a null header with status 402 still happens when `Access-Control-Expose-Headers` omits `PAYMENT-REQUIRED`, including when the value is `*` and the fetch uses `credentials: "include"`. curl shows the header in that case. Check exposure before calling the server a broken x402 endpoint.
2. Status 402 and a `WWW-Authenticate` scheme of `Payment`, with no `PAYMENT-REQUIRED` header: MPP challenge. This is not a broken x402 response.
3. Status 401 and problem code `receipt_required`: MPP receipt check. This is not an x402 failure and it is not a new MPP challenge.
4. Any other status stays unclassified. A 401 whose problem code is something else is not `receipt_required`.

The failing client required `PAYMENT-REQUIRED` on every 402 and treated the other two shapes as a bad x402 parse. Branching on the three shapes above is the fix. No payment was sent to check it.
