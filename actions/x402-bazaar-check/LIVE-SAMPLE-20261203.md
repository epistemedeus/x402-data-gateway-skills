# x402 bazaar check live sample 2026-12-03

Unpaid probes only. No payment header, no request body, and no settlement.
Run window: 2026-12-03T05:59:39Z to 2026-12-03T05:59:45Z UTC.
Checker: x402-bazaar-check 0.1.0. User-Agent: `x402-bazaar-check/0.1.0 (unpaid read-only; contact@neomorphic.io)`.
Each URL was requested with GET, then HEAD, then OPTIONS. Every request included `X-Pilot-QA: 1`.
`paid` is false, `settled` is false, and `catalogLookup` is false. The catalog GET below is separate from the checker.

Coinbase x402 Bazaar has no submit form. A route is indexed only when its 402 challenge exposes valid `extensions.bazaar` metadata and one payment has settled through the CDP facilitator with `paymentPayload.resource`. `challengeReady` means the unpaid challenge passed this check. Indexing still requires that settled payment.

## Catalog page used to choose URLs

Unpaid GET `https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=http&limit=20&offset=0` returned HTTP 200.
The JSON `x402Version` was 2. `pagination` was limit 20, offset 0, total 92850. The total is the catalog `pagination.total` field.
The first six URLs are `resource` values from that page. The seventh URL is the Pilot seller-integrity route, which was absent from this page.
Catalog amount values below are the catalog `accepts` amount strings, copied as atomic unit strings.

| Resource | On this page | Catalog input method | Catalog network | Catalog amount string |
| --- | --- | --- | --- | --- |
| `https://keyring-agent.blockchhub.link/api/send-native` | yes | GET | `eip155:8453` | `50000` |
| `https://x402.tbs-digital.com/weather/current` | yes | GET | `eip155:8453` | `2000` |
| `https://www.api-xpay.com/x402/ping` | yes | GET | `eip155:8453` | `5000` |
| `https://api.agents-trust.com/recommend` | yes | GET | `eip155:8453` | `10000` |
| `https://x402.clashofcoins.com/shop/x402/buy` | yes | POST | `eip155:8453` | `20000` |
| `https://api.exa.ai/search` | yes | POST | `eip155:8453` | `7000` |
| `https://agents.samedaydesk.com/commerce/seller-integrity-audit` | no |  |  |  |

## Probe results

Byte columns are the GET response. Raw line is the on-the-wire `PAYMENT-REQUIRED` line including CRLF. Value is the header value. Header block is the status line, every header line, and the ending blank line. A canonical payment line is 20 bytes longer than its value.

| Resource | GET | HEAD | OPTIONS | Raw line | Value | Header block | Challenge ready |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `https://keyring-agent.blockchhub.link/api/send-native` | 402 | 200 | 204 | 1780 | 1760 | 2759 | yes |
| `https://x402.tbs-digital.com/weather/current` | 402 | 400 | 204 | 6972 | 6952 | 8051 | yes |
| `https://www.api-xpay.com/x402/ping` | 402 | 402 | 204 | 1844 | 1824 | 2950 | yes |
| `https://api.agents-trust.com/recommend` | 402 | 405 | 204 | 7300 | 7280 | 8106 | yes |
| `https://x402.clashofcoins.com/shop/x402/buy` | 402 | 400 | 204 | 2252 | 2232 | 4016 | yes |
| `https://api.exa.ai/search` | 404 | 404 | 204 | 0 | 0 | 841 | no |
| `https://agents.samedaydesk.com/commerce/seller-integrity-audit` | 400 | 400 | 204 | 0 | 0 | 926 | no |

Report totals: errors 2, warnings 6, ok false.
Five catalog URLs returned HTTP 402 with `challengeReady` yes. On each of those 402 responses, raw line bytes minus value bytes is 20.
Two URLs failed the check, so the checker attached one failure next step. The five passing targets have `fixSnippet` null.

## Challenges that passed

Observed `accepts` fields are copied from the decoded `PAYMENT-REQUIRED` header. `amount` is the atomic string from that header.

### `https://keyring-agent.blockchhub.link/api/send-native`

Document source: `header`. x402Version 2. Bazaar input: http GET.
- scheme `exact`, network `eip155:8453`, amount `50000`, asset `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, payTo `0x17cd53C04D707eF0Dd615EF56c633f02915a7905`, maxTimeoutSeconds 3600.
The catalog amount string `50000` matches a probed amount string.
HEAD returned HTTP 200 and the HEAD response had no `PAYMENT-REQUIRED` header. The challenge check uses GET.
No findings.

### `https://x402.tbs-digital.com/weather/current`

Document source: `header`. x402Version 2. Bazaar input: http GET.
- scheme `exact`, network `eip155:8453`, amount `2000`, asset `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, payTo `0xd6fCE15298Fc9D60f867d9455D497177Da9BFB0a`, maxTimeoutSeconds 300.
The catalog amount string `2000` matches a probed amount string.
Warnings, which do not clear `challengeReady`:
- `payment_required_line_near_limit`: PAYMENT-REQUIRED raw line is 6972 bytes, above 6500 and at or under 8190. Value bytes are 6952. Header block bytes are 8051.
- `header_block_near_limit`: Response header block is 8051 bytes, above 6500 and at or under 8190.

### `https://www.api-xpay.com/x402/ping`

Document source: `header`. x402Version 2. Bazaar input: http GET.
- scheme `exact`, network `eip155:8453`, amount `5000`, asset `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, payTo `0x589a2314a2E05F45e40C4823Da3Ba58D421dB3d8`, maxTimeoutSeconds 60.
The catalog amount string `5000` matches a probed amount string.
No findings.

### `https://api.agents-trust.com/recommend`

Document source: `header`. x402Version 2. Bazaar input: http GET.
- scheme `exact`, network `eip155:8453`, amount `10000`, asset `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, payTo `0x96368628b679a459FE69815bacCa5CB0232AC397`, maxTimeoutSeconds 300.
- scheme `exact`, network `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp`, amount `10000`, asset `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`, payTo `4syngecZXG1XeiVffWC1vLxpwxHyZnZj8gtBZyJt5DRX`, maxTimeoutSeconds 300.
- scheme `exact`, network `algorand:wGHE2Pwdvd7S12BL5FaOP20EGYesN73k`, amount `10000`, asset `31566704`, payTo `N6PN2Z6Q2JZV6SKWRN7WO334NPUBEPDPBABOZTRRVN5GAPKQGDZQ6VWW6Q`, maxTimeoutSeconds 300.
The catalog amount string `10000` matches a probed amount string.
Warnings, which do not clear `challengeReady`:
- `payment_required_line_near_limit`: PAYMENT-REQUIRED raw line is 7300 bytes, above 6500 and at or under 8190. Value bytes are 7280. Header block bytes are 8106.
- `header_block_near_limit`: Response header block is 8106 bytes, above 6500 and at or under 8190.
- `bazaar_schema_draft`: extensions.bazaar.schema $schema should be https://json-schema.org/draft/2020-12/schema.
- `schema_keyword_skipped`: The bazaar schema uses JSON Schema keywords this check does not evaluate: anyOf, pattern. Those constraints were not applied.

### `https://x402.clashofcoins.com/shop/x402/buy`

Document source: `header`. x402Version 2. Bazaar input: http POST. The catalog input method for this row is POST, and the unpaid GET still returned the 402.
- scheme `exact`, network `eip155:8453`, amount `20000`, asset `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, payTo `0x8b29DABD6fBb5A09DAcbC7978eaed66A8540721d`, maxTimeoutSeconds 300.
The catalog amount string `20000` matches a probed amount string.
No findings.

## Challenges that did not pass

### `https://api.exa.ai/search`

The catalog row says input method POST. This check sends no JSON body. Unpaid GET and HEAD returned HTTP 404. OPTIONS returned HTTP 204. No `PAYMENT-REQUIRED` header was present, so the probe observed no amount, asset, or payTo.
The fix snippet uses angle-bracket placeholders for scheme, network, amount, asset, payTo, maxTimeoutSeconds, and description. An angle-bracket value is a placeholder.

### `https://agents.samedaydesk.com/commerce/seller-integrity-audit`

This URL was not on the catalog page above. Unpaid GET and HEAD returned HTTP 400. OPTIONS returned HTTP 204. No `PAYMENT-REQUIRED` header was present.
A separate unpaid GET in the same window, with the same User-Agent and `X-Pilot-QA: 1`, returned this JSON body:

```json
{"ok":false,"product":"samedaydesk-seller-integrity-audit","error":"origin and route are required","charged":false,"boundary":{"credentialsUsed":false,"targetPaymentSigned":false,"targetPaymentSent":false}}
```

`charged` is false. The body says `origin` and `route` are required. The probe sent no query string. The fix snippet for this target uses the same angle-bracket placeholders as the Exa target.

## Failure next step

Because the report has errors, `nextStep` is present once. It is omitted when every target has no errors.

Coinbase x402 Bazaar has no submit form. Indexing requires a 402 that exposes valid extensions.bazaar metadata and one settled payment through the CDP facilitator with paymentPayload.resource. This check did not send a payment. Review the conformance index, then use the seller handoff if a person should apply the fix.

- https://neomorphic.io/lab/conformance-index/
- https://samedaydesk.com/start.md

Contact: contact@neomorphic.io
