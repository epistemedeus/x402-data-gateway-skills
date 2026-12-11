# BILLING

Pay-per-call and prepaid top-up rules for agents. The live HTTP challenge is the authority for the amount and the recipient. This template leaves both unset. Replace every `{{PLACEHOLDER}}` with the operator's own terms. Do not copy an amount from this repository.

## Rails

x402. An unpaid call can answer HTTP 402 with `PAYMENT-REQUIRED`. The paid retry carries the proof that header describes. A settled response can include `PAYMENT-RESPONSE`. Spec: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/transports-v2/http.md

MPP, the Machine Payments Protocol. An unpaid response can carry `WWW-Authenticate: Payment`. The retry follows that challenge. This template does not name a chain, an asset, or a recipient.

## Pay per call

`{{PAY_PER_CALL_TERMS}}`

The live 402 challenge overrides any sentence an operator later writes here.

## Prepaid top-up

Path: `{{TOP_UP_PATH}}`

Terms: `{{TOP_UP_TERMS}}`

Leave both empty until the operator publishes them. This template does not include a payment URL.

## Wire budget

Run x402 wire watch on the route before publishing a challenge:

- A response header line or the response header block over 8,190 bytes fails. Above 6,500 bytes warns.
- `Access-Control-Expose-Headers` names `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE` when a challenge is present.
- `resource.tags` has at most 5 entries. Spec: https://raw.githubusercontent.com/x402-foundation/x402/ab40a491a32de8378f86017e680190c52ebb6bfb/specs/extensions/bazaar.md

## Machine record

```json
{
  "rails": ["x402", "mpp"],
  "price": null,
  "payee": null,
  "payPerCallTerms": "{{PAY_PER_CALL_TERMS}}",
  "prepaidTopUp": {
    "path": "{{TOP_UP_PATH}}",
    "terms": "{{TOP_UP_TERMS}}"
  },
  "x402": {
    "challengeStatus": 402,
    "challengeHeader": "PAYMENT-REQUIRED",
    "responseHeader": "PAYMENT-RESPONSE"
  },
  "mpp": {
    "challenge": "WWW-Authenticate: Payment"
  }
}
```

`price` and `payee` stay null in this starter. The operator replaces this record with terms from their own service. The wire watch CI step is in `README.md`.
