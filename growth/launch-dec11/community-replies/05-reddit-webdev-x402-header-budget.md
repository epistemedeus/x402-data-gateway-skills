# r/webdev

posted: false

Topic: HTTP 402 `PAYMENT-REQUIRED` larger than the proxy can buffer.

## Reply

If a paid route returns 502 only when the 402 challenge is attached, measure the header block before you touch `proxy_buffer_size`.

This morning we decoded 647 live `PAYMENT-REQUIRED` values. 541 were at or under 6,500 bytes. 28 were between 6,501 and 8,192. 78 were over 8,192 bytes, or the whole header block was over 8,192. nginx's `proxy_buffer_size` is commonly 8k. When the upstream header block does not fit, the client sees 502. Raising the buffer hides that from nginx and still breaks any caller that enforces the 6,500 byte value limit.

Pass shape:

- one header, base64 JSON or raw JSON
- `x402Version` 2
- `extensions.bazaar` present
- value bytes <= 6,500
- `Access-Control-Allow-Origin: *`
- `Access-Control-Expose-Headers` includes `payment-required` (the check lowercases the token, so `PAYMENT-REQUIRED` matches)

A compact body that stays under the line:

```json
{
  "x402Version": 2,
  "accepts": [{ "scheme": "exact", "network": "eip155:8453" }],
  "extensions": { "bazaar": { "discoverable": true } }
}
```

Put your own network, payee, and amount in, then count `TextEncoder` bytes of the base64 value. A second copy of the same JSON in `WWW-Authenticate` is enough to cross 8,192.

```bash
curl -sS -D - -o /dev/null --http1.1 --max-redirs 0 --max-time 6 "$TARGET"
```

Of 648 live HTTP 402s in that run, 395 also failed CORS: no `Access-Control-Allow-Origin`, or the expose list omitted `payment-required`. A browser client cannot read the challenge in that state even when the byte count is fine.

`agent-rail-kit` throws `RailBudgetError` instead of writing a header over the budget. The stock challenge is checked at import.

https://github.com/epistemedeus/x402-data-gateway-skills/tree/b2d490368bfc2eda4dbb7f785f776f20c668924f/packages/agent-rail-kit
