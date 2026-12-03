# Commons batch 17

Read-only packet for `epistemedeus/x402-data-gateway-skills`. Contact: contact@neomorphic.io. Research method: x-twitter-agentic-research v1.5.

Every probe was unpaid. The x402 rows used GET, HEAD, and OPTIONS. MCP rows used GET plus one POST whose JSON-RPC method was initialize and whose protocolVersion was 2025-03-26. No tools/call was sent. No payment header was sent. No form was submitted. Redirects were not followed. Each request sent `X-Pilot-QA: 1` and `User-Agent: x402-commons-batch17-readonly/1.0 (unpaid GET; contact@neomorphic.io)`, plus `Origin: https://example.com` and `Accept-Encoding: identity`, over HTTP/1.1.

## Baselines

GET https://neomorphic.io/commons/units.json returned HTTP 200, 1096777 bytes, SHA-256 `5ae8cbe7b0a2e7bdcf73304e0b9fd652a39eed52ec6d37dc4c4e1eeecb93a098`. The `data` array held 305 objects. Dedup used every unit id, every signature key, every provider that is a hostname, and every https URL and host in those objects.

GET of the Run 38 v4 index returned HTTP 200, 1184329 bytes, SHA-256 `8d7ce318dbc60d46132df5806f43fc21838548388afa8e2dcd865a455a5331c6`. `results` held 386 targets. That file's probe block records research method x-twitter-agentic-research v1.5, `verified_receipts_at_or_above_10_usd` 0, and the same three header byte names used below. Numbers in this packet are from this run's curl output. They are not copied out of that index.

A host already named by the 305 unit catalog was not filed. A URL already present in that catalog was not used as an observation URL. Shared documentation hosts are cited only as `doc` sources, and those doc URLs are not observation URLs in the 305.

Candidate x402 URLs also came from a sample of the public CDP discovery document at `https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources`. The offset 0 page reported `pagination.total` 93428. This run read limit 40 at offsets 0, 400, 2000, 8000, 25000, 60000, and 90000, then kept one resource URL per host that was absent from both the catalog and the 386 target hosts. Those URLs were probed. Hosts that did not show a Tier-1 defect were not filed.

One screened host, `foundry-par007-machine-revenue-mainnet.inference-chip-index.workers.dev`, returned HTTP 402 with raw_payment_required_line_bytes 8448. Its hostname is longer than the 48 character provider field, so no unit was filed.

## Byte accounting

Header files are the bytes curl wrote with `-D` on HTTP/1.1, including the status line, every header line, and the blank line.

1. `raw_payment_required_line_bytes` is the on-wire PAYMENT-REQUIRED line plus its CRLF. The on-wire name in this batch was 16 bytes (`PAYMENT-REQUIRED`, `Payment-Required`, or `payment-required`).
2. `payment_required_value_bytes` is the bytes after the colon and the single following space.
3. `full_response_header_bytes` is the whole header file.

The reconstructed line is the 18 byte prefix `PAYMENT-REQUIRED: ` plus the value plus CRLF. On every 402 in this batch that length equals the raw line. Four of those bodies are the two byte JSON object `{}`, so the challenge a client must read is the header. A value or raw line over 8190 bytes fails. `resource.tags` over 5 fails. `bazaar_header_ready` is true only when the decoded header has `extensions.bazaar.info` and `extensions.bazaar.schema` as objects. A response with `x-vercel-error: DEPLOYMENT_DISABLED`, or an HTML body with a parked-domain marker, is rejected. None of the 25 observations matched that filter.

Verified receipts at or above 10 USD: 0. This packet does not treat these QA probes as customer traffic or as revenue.

## The 25 units

| Unit | HTTP | Code | Host class |
| --- | ---: | --- | --- |
| `ku_6d296bb518c1efac46604936be3e3b1d` | 402 | `payment-required-line-over-8190` | in v4, absent from the 305 |
| `ku_64cfd59321c8725713780ddfecbd636f` | 402 | `payment-required-line-over-8190` | in v4, absent from the 305 |
| `ku_4842dd5cb8a5a3c169b53f472a69da3a` | 402 | `payment-required-line-over-8190` | in v4, absent from the 305 |
| `ku_1abdcea55e6c1e5c6ebf921d2fbd7e94` | 402 | `payment-required-line-over-8190` | in v4, absent from the 305 |
| `ku_0801bed50535191f541414d578ba887c` | 402 | `resource-tags-over-5` | absent from v4 targets |
| `ku_02fbbc4101c8553d57ff7a5a02d8b5cd` | 402 | `resource-tags-over-5` | absent from v4 targets |
| `ku_77f825295bfb6323617ccbfc4883b7e3` | 402 | `resource-tags-over-5` | absent from v4 targets |
| `ku_ccc2a15f8d30ca7c1e71b30f2f6d610f` | 402 | `expose-headers-omit-payment` | absent from v4 targets |
| `ku_6b408e4a1e1c27b05b2fa8205201428b` | 402 | `expose-headers-omit-payment` | absent from v4 targets |
| `ku_31072683ea875e98f2cf3df1ebd0f503` | 402 | `expose-headers-omit-payment` | absent from v4 targets |
| `ku_b29f83717e4d9f0a88b254016aefee8f` | 402 | `bazaar-header-not-ready` | absent from v4 targets |
| `ku_8473cfa12f8fa5c732ebbab6b6a5468b` | 402 | `bazaar-header-not-ready` | in v4, absent from the 305 |
| `ku_70dbc2bd6598a72d2ab71ea24f206328` | 403 | `initialize-origin-rejected` | in v4, absent from the 305 |
| `ku_00ab4ea9890378579689b2ef133d3140` | 401 | `initialize-not-jsonrpc` | in v4, absent from the 305 |
| `ku_75f91e69838f82cbef1fc23cd8b84d0e` | 404 | `registry-remote-mismatch` | in v4, absent from the 305 |
| `ku_59348e55541a86cea056a6f056a53737` | 401 | `initialize-auth-rejected` | in v4, absent from the 305 |
| `ku_dc3b787e4d80a9c3275e2e8c5203902d` | 200 | `agent-card-version-missing` | in v4, absent from the 305 |
| `ku_b9c827b2e0daedba03fc42fe83f5bfb2` | 200 | `agent-card-capabilities-not-object` | in v4, absent from the 305 |
| `ku_c24cf68f086d5567f53fa72cad2ea395` | 200 | `agent-card-signatures-absent` | in v4, absent from the 305 |
| `ku_658557acd19351e294e291a46e5a4804` | 200 | `agent-card-legacy-mismatch` | in v4, absent from the 305 |
| `ku_125be101ce4ac7e7842554bac27cca44` | 200 | `auth-md-case-mismatch` | in v4, absent from the 305 |
| `ku_dd479f300b76fb31f1bc9b24ef8292e1` | 200 | `auth-md-case-mismatch` | in v4, absent from the 305 |
| `ku_55703ab9ffc5ffdd138413d2f95effb6` | 200 | `auth-md-case-mismatch` | in v4, absent from the 305 |
| `ku_f80e8eef0a6baeea4a9db4d2078ac76a` | 200 | `navigator-modelcontext-still-published` | absent from v4 targets |
| `ku_65ad7700d290e749a34183ac40da82fb` | 200 | `navigator-modelcontext-removal` | absent from v4 targets |

## x402

### Marine depth 402 line is 12656 bytes

The marine depth challenge sends a PAYMENT-REQUIRED line of 12656 bytes, over the 8190 byte line limit, and does not expose the payment headers.

Unpaid HTTP/1.1 GET of https://api.geoprimitives.dev/v1/marine/depth at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 12656. payment_required_value_bytes is 12636. full_response_header_bytes is 13237. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 12656 bytes. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. HEAD returned HTTP 400. OPTIONS returned HTTP 404. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 1. The unpaid offer amount field is 5000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. HEAD returned 400 and OPTIONS returned 404, so only GET carries the 402 line. The body is the two byte JSON object {}.

Fix command:

```
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.geoprimitives.dev/v1/marine/depth'
```

### Honeypot 402 line is 11324 bytes

The honeypot challenge sends a PAYMENT-REQUIRED line of 11324 bytes, over the 8190 byte line limit. Expose headers already name both payment headers.

Unpaid HTTP/1.1 GET of https://onchainpulse.theaslangroupllc.com/api/facet/honeypot at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 11324. payment_required_value_bytes is 11304. full_response_header_bytes is 11951. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 11324 bytes. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE. Missing expose names: none. HEAD returned HTTP 402. OPTIONS returned HTTP 204. The body is 8523 bytes, SHA-256 c6496f43c5aa107490c037a076603e0a50870a7eccc6860c923d60fb23f82f20. x402Version 2. accepts 14. The unpaid offer amount field is 5000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. HEAD repeated the 402 and the same raw line length. OPTIONS returned 204.

Fix command:

```
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://onchainpulse.theaslangroupllc.com/api/facet/honeypot'
```

### Dossier 402 line is 8260 bytes

The dossier challenge sends a PAYMENT-REQUIRED line of 8260 bytes, over the 8190 byte line limit. Expose headers already name both payment headers.

Unpaid HTTP/1.1 GET of https://api.pacta.wtf/v1/x402/dossier at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 8260. payment_required_value_bytes is 8240. full_response_header_bytes is 9429. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 8260 bytes. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE, WWW-Authenticate, X-Pacta-Pricing-Mode, X-Pacta-Cache, Retry-After, Pacta-Idempotent-Replay, X-Meter-Limit, X-Meter-Remaining, X-Meter-Reset. Missing expose names: none. HEAD returned HTTP 405. OPTIONS returned HTTP 204. The body is 10544 bytes, SHA-256 386744f67673ff6ee560b2bb13adafb3bc26148319072af5077ddf17c22443c1. x402Version 2. accepts 1. The unpaid offer amount field is 50000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. HEAD returned 405 and OPTIONS returned 204. The line failure is on GET.

Fix command:

```
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.pacta.wtf/v1/x402/dossier'
```

### Dipscan 402 line is 12992 bytes

The dipscan challenge sends a PAYMENT-REQUIRED line of 12992 bytes, over the 8190 byte line limit. resource.tags is absent and the expose list is absent.

Unpaid HTTP/1.1 GET of https://solpulsedata.duckdns.org/v1/dipscan?min_score=60 at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 12992. payment_required_value_bytes is 12972. full_response_header_bytes is 13342. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 12992 bytes. resource.tags count is absent. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. HEAD returned HTTP 402. OPTIONS returned HTTP 400. The body is 659 bytes, SHA-256 835fbab5b51c03d2d2999e91d5c4e5b0a8e91f14b02fc1f146c6341b8a075c2e. x402Version 2. accepts 2. The unpaid offer amount field is 20000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. HEAD repeated HTTP 402 and the same raw line length. OPTIONS returned 400.

Fix command:

```
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://solpulsedata.duckdns.org/v1/dipscan?min_score=60'
```

### Unwrap route sends 8 resource tags

The unwrap 402 puts 8 strings in resource.tags. The cap is 5. The expose list is also absent.

Unpaid HTTP/1.1 GET of https://unwrap.use.x402atlas.com/ at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 5716. payment_required_value_bytes is 5696. full_response_header_bytes is 5965. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 5716 bytes. resource.tags count is 8. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. HEAD returned HTTP 405. OPTIONS returned HTTP 405. The body is 2112 bytes, SHA-256 67291d0f5055fd88dc5ac4eb35f622a9e298c096de544163291c9f255b57a8bd. x402Version 2. accepts 4. The unpaid offer amount field is 9000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The tag count measured from the decoded PAYMENT-REQUIRED object is 8.

Fix command:

```
node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://unwrap.use.x402atlas.com/' --no-preflight --json
```

### Tweet route sends 10 resource tags

The tweet 402 puts 10 strings in resource.tags. The cap is 5. The expose list is also absent.

Unpaid HTTP/1.1 GET of https://xmedia.use.x402atlas.com/tweet at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 5476. payment_required_value_bytes is 5456. full_response_header_bytes is 5725. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 5476 bytes. resource.tags count is 10. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. HEAD returned HTTP 405. OPTIONS returned HTTP 405. The body is 2181 bytes, SHA-256 a39c2323c2be06949ead58708c088c905d4c54cf663a7b850b99d8c151978813. x402Version 2. accepts 4. The unpaid offer amount field is 5000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The tag count measured from the decoded PAYMENT-REQUIRED object is 10.

Fix command:

```
node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://xmedia.use.x402atlas.com/tweet' --no-preflight --json
```

### Random route sends 6 resource tags

The random 402 puts 6 strings in resource.tags. The cap is 5. Expose headers already name both payment headers. HEAD returned 200 and hid the challenge.

Unpaid HTTP/1.1 GET of https://quartermaster.surewhynot.app/v1/random at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 2528. payment_required_value_bytes is 2508. full_response_header_bytes is 3509. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 2528 bytes. resource.tags count is 6. bazaar_header_ready is true. Access-Control-Expose-Headers is PAYMENT-REQUIRED,PAYMENT-RESPONSE,X-PAYMENT-RESPONSE,X-Payment-Notice,Retry-After. Missing expose names: none. HEAD returned HTTP 200. OPTIONS returned HTTP 204. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 2. The unpaid offer amount field is 1000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The tag count measured from the decoded PAYMENT-REQUIRED object is 6. The body is the two byte JSON object {}.

Fix command:

```
node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://quartermaster.surewhynot.app/v1/random' --no-preflight --json
```

### BTC price 402 hides payment headers

The BTC price 402 has 5 resource tags and a 2116 byte payment line, and Access-Control-Expose-Headers is absent.

Unpaid HTTP/1.1 GET of https://vibesprings.net/api/price/btc-usd at 2026-12-03T09:21:28Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 2116. payment_required_value_bytes is 2096. full_response_header_bytes is 3070. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 2116 bytes. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. HEAD returned HTTP 402. OPTIONS returned HTTP 204. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 1. The unpaid offer amount field is 2000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The line is at or under 8190 and resource.tags is at the cap of 5, so the failing check is the expose list. The body is the two byte JSON object {}.

Fix command:

```
node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://vibesprings.net/api/price/btc-usd' --no-preflight --json
```

### Proxy 402 hides payment headers

The proxy 402 has 5 resource tags and a 3032 byte payment line, and Access-Control-Expose-Headers is absent.

Unpaid HTTP/1.1 GET of https://gate402.app/v1/proxy at 2026-12-03T09:21:50Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 3032. payment_required_value_bytes is 3012. full_response_header_bytes is 3558. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 3032 bytes. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. HEAD returned HTTP 402. OPTIONS returned HTTP 402. The body is 3803 bytes, SHA-256 38661a1bf8de82339f864e7296d9e2412e85debb41ff6ec3253bc152fa0d2fa8. x402Version 2. accepts 3. The unpaid offer amount field is 2000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The line is at or under 8190 and resource.tags is at the cap of 5, so the failing check is the expose list.

Fix command:

```
node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://gate402.app/v1/proxy' --no-preflight --json
```

### Notary time 402 hides payment headers

The notary time 402 has 5 resource tags and a 3008 byte payment line, and Access-Control-Expose-Headers is absent. HEAD returned 200.

Unpaid HTTP/1.1 GET of https://notary.genexxis.com/time at 2026-12-03T09:21:50Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 3008. payment_required_value_bytes is 2988. full_response_header_bytes is 5068. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 3008 bytes. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. HEAD returned HTTP 200. OPTIONS returned HTTP 404. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 1. The unpaid offer amount field is 3000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The line is at or under 8190 and resource.tags is at the cap of 5, so the failing check is the expose list. The body is the two byte JSON object {}.

Fix command:

```
node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://notary.genexxis.com/time' --no-preflight --json
```

### Tasks 402 has no bazaar extension

The tasks 402 decodes to x402Version 2 with resource.tags of 4 and no extensions object, so bazaar_header_ready is false.

Unpaid HTTP/1.1 GET of https://brain.usebrainchain.com/x402/tasks at 2026-12-03T09:21:50Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 1860. payment_required_value_bytes is 1840. full_response_header_bytes is 2706. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 1860 bytes. resource.tags count is 4. bazaar_header_ready is false. Access-Control-Expose-Headers is PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE. Missing expose names: none. HEAD returned HTTP 402. OPTIONS returned HTTP 204. The body is 1133 bytes, SHA-256 da3aaf253dbdfce260fff10ee53d5a0e3029e11ba95dab7bd878c7d5682ee9c8. x402Version 2. accepts 4. The unpaid offer amount field is 1000000 on eip155:4663. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The decoded header has no extensions object. bazaar_header_ready requires extensions.bazaar.info and extensions.bazaar.schema to both be objects.

Fix command:

```
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://brain.usebrainchain.com/x402/tasks'
```

### Token price bazaar object has no schema

The token price 402 has extensions.bazaar with name, description, and category only. info and schema are absent, so bazaar_header_ready is false.

Unpaid HTTP/1.1 GET of https://api.anchor-x402.com/v1/price/token at 2026-12-03T09:21:50Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 3120. payment_required_value_bytes is 3100. full_response_header_bytes is 3437. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length equals the raw line at 3120 bytes. resource.tags count is 4. bazaar_header_ready is false. Access-Control-Expose-Headers is payment-response, x-payment-response, payment-required, payment-error. Missing expose names: none. HEAD returned HTTP 402. OPTIONS returned HTTP 200. The body is 2180 bytes, SHA-256 2149e2bfad4c9737d6aae16ecf7a46d8f54909624a09339af3796f9fc6c68f93. x402Version 2. accepts 4. The unpaid offer amount field is 1000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. extensions.bazaar is present and its keys are name, description, and category. It has no info object and no schema object.

Fix command:

```
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.anchor-x402.com/v1/price/token'
```

## MCP

### Adako initialize rejects this Origin

GET 2026-12-03T09:21:50Z returned HTTP 405 Allow POST with an empty body, SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855, full_response_header_bytes 629. POST initialize protocolVersion 2025-03-26 at 2026-12-03T09:21:50Z returned HTTP 403 HTTP/1.1 403 Forbidden. full_response_header_bytes 640. body_bytes 82. body_sha256 d657635e6c522ec9e251a789766d098e8ec32e2495397aee5334eed61ab10c97. The JSON-RPC error code is -32000 and the message is Origin not allowed. The registry latest document names version 0.3.2, status active, isLatest true, remote type streamable-http, url https://adako.ai/mcp. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://adako.ai/mcp' --json
```

### AI GameDev initialize is not JSON-RPC

GET at 2026-12-03T09:21:50Z returned HTTP 405 Allow POST, body_bytes 18, body_sha256 e3933184560739b70b60e2d0e48a6c7d7e18f76d95362e11f4155267700ac3a7, full_response_header_bytes 804. POST initialize 2025-03-26 at 2026-12-03T09:21:50Z returned HTTP 401. Content-Type application/json. body_bytes 103. body_sha256 b5e57338d6d0a568de7c3896065fc343770c875f0bab86ca694e6a26450b4d8b. full_response_header_bytes 705. The body is an OAuth style object with error invalid_token. It has no jsonrpc field and no result. The registry latest document names version 1.0.0, status active, isLatest true, remote type streamable-http, url https://aigamedev.ai/mcp. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://aigamedev.ai/mcp' --json
```

### Avioverse /mcp is not the registry remote

GET and POST of https://avioverse.aero/mcp at 2026-12-03T09:21:51Z both returned HTTP 404 text/html, body_bytes 69723, body_sha256 a279cba4c6329f38db7714f62ed3d66825d7b3455c5d3764922c119eec4fde17, full_response_header_bytes 1110. The body is an HTML document, not JSON-RPC. The registry latest document names version 2.0.0, status active, isLatest true, and one remote of type streamable-http at https://mcp.avioverse.aero/mcp. A separate unpaid POST initialize of that remote at 2026-12-03T09:21:50Z returned HTTP 401 JSON-RPC code -32000, body_sha256 9de5c30cc9c9f49ab63e5c2d64c012d275671605e1a2d69583d4a6505dd7f767, body_bytes 107. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The 404 page did not match a parked-domain marker and x-vercel-error was absent.

Fix command:

```
python3 actions/mcp-registry-lint/mcp_registry_lint.py --name 'aero.avioverse/library' --json
```

### inference.sh initialize requires auth

https://sh.inference.ac returns HTTP 301 to https://api.inference.sh/mcp and was not followed. GET of the registry remote at 2026-12-03T09:21:50Z returned HTTP 401 application/problem+json, body_bytes 127, body_sha256 6c16fd79fbc5f68ff35d3c1fde6d9ece4c65bcb5dc7de9fe6c3a9016f3c34530. POST initialize 2025-03-26 at 2026-12-03T09:21:51Z returned HTTP 401. full_response_header_bytes 1764. body_bytes 85. body_sha256 777d688c0e32a2a911eacf5356f0ff11107e48ac3c6d90260ad09933896d8785. The JSON-RPC error code is -32000 and the message is Authentication required. The registry document status is active and isLatest is true. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://api.inference.sh/mcp' --json
```

## A2A

### Agentalog card omits version

GET https://agentalog.com/.well-known/agent-card.json at 2026-12-03T09:21:50Z returned HTTP/1.1 200 OK. Content-Type application/json; charset=utf-8. body_bytes 18570. body_sha256 b79dae3e8a2989f699807e13fa9eb16de92724ebf40b12e52e0699d59c83ab24. full_response_header_bytes 407. The object has name, description, url, capabilities as an object, skills, defaultInputModes, and defaultOutputModes. The version field is absent. supportedInterfaces is absent. interfaces is a list whose first item has transport streamable-http and url https://agentalog.com/mcp. The protocol field is mcp. signatures is absent. A v0.3 reading requires a version string. A v1 reading looks for supportedInterfaces, which this card does not use. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://agentalog.com' --json
```

### Kronos capabilities is not an object

GET https://kronossignals.com/.well-known/agent-card.json at 2026-12-03T09:21:51Z returned HTTP/1.1 200 OK. body_bytes 20824. body_sha256 4c910c2ac4c8b178b5589f561b0cf66d84c4f058c05f1edfb1e51df76bfcb627. full_response_header_bytes 469. name and version 1.0.0 are strings. capabilities is the list streaming_false, push_notifications_false, state_transition_history_false. The url field is absent. supportedInterfaces is absent, so this is a v0.3 shape. defaultInputModes and defaultOutputModes are absent. skills is a list of 36 items. signatures is absent. The checker requires capabilities to be an object. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://kronossignals.com' --json
```

### Global Database card has no signatures

GET https://a2a.globaldatabase.com/.well-known/agent-card.json at 2026-12-03T09:21:51Z returned HTTP/1.1 200 OK. body_bytes 8982. body_sha256 9ad01946a6990cfd8ae33756b2e6c30e994a4fd5eab9e2d5bfc2c813ba09eea3. full_response_header_bytes 192. supportedInterfaces has one item with protocolBinding JSONRPC, protocolVersion 1.0, and url https://a2a.globaldatabase.com. version is 0.1.0. capabilities is an object. skills has 13 items. defaultInputModes and defaultOutputModes are present. securitySchemes names gdbOAuth. securityRequirements is present. The signatures field is absent. signature checks run only when signatures is present, so this card records signatureVerification not-present. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://a2a.globaldatabase.com' --json
```

### agentswarm legacy card disagrees

GET https://agentswarm-remote.andrew-4ad.workers.dev/.well-known/agent-card.json at 2026-12-03T09:21:51Z returned HTTP 200, body_bytes 2000, body_sha256 9325c01fd766cd1cc8d554a41b306e0768251b4df0b0c8e107af02b0abb72f05, full_response_header_bytes 848. That object is version 1.1.1, name agentswarm.space, with supportedInterfaces for protocolVersion 1.0 and 0.3 on the same https url. capabilities is an object. signatures is absent. GET https://agentswarm-remote.andrew-4ad.workers.dev/.well-known/agent.json at 2026-12-03T09:21:51Z returned HTTP 200, body_bytes 1864, body_sha256 15e2ad94194dba35b28b2e7261b25fafbda412c2e1e31a9740d40d75cf2d0f4d, full_response_header_bytes 854. That object has url and protocolVersion 0.3.0 and preferredTransport JSONRPC, and it has no supportedInterfaces and no signatures. The two bodies are not equal. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://agentswarm-remote.andrew-4ad.workers.dev' --json
```

## Agentic storefront

### aptu AUTH.md returns 404

Unpaid GETs with redirects disabled. https://aptu.dev/auth.md at 2026-12-03T09:21:51Z returned HTTP 200 text/markdown, body_bytes 2156, body_sha256 24cbed8c10e8bfb55fa12f5904ae910f2960e6fd37ecd501ce32c854cfc1d523, full_response_header_bytes 1633. https://aptu.dev/AUTH.md returned HTTP 404 no content type, body_bytes 0, body_sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855, full_response_header_bytes 1505. billing.md returned HTTP 404 body_sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 body_bytes 0. BILLING.md returned HTTP 404 body_sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 body_bytes 0. llms.txt returned HTTP 200 text/plain, body_bytes 7790, body_sha256 61a22d77ba942de4fdf9fbed8b9e24b7af020c2e10128c4f769805e1271f789a. Paths are case-sensitive. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/agent-storefront-lint/agent_storefront_lint.py --url 'https://aptu.dev' --json
```

### ipvolt AUTH.md returns 404

Unpaid GETs with redirects disabled. https://ipvolt.com/auth.md at 2026-12-03T09:21:51Z returned HTTP 200 text/markdown; charset=utf-8, body_bytes 21406, body_sha256 fb49f9189f3c5f01a9acce0bd28dab89e35041ce1f0b99d0db30236067ad53b0, full_response_header_bytes 1030. https://ipvolt.com/AUTH.md returned HTTP 404 application/json; charset=utf-8, body_bytes 21, body_sha256 d2dfdc9511fbeaa0701d1f8730f4989313b062ca1b61a2bd8bed8f4f5d654b5d, full_response_header_bytes 974. billing.md returned HTTP 404 body_sha256 023d4172a5746c1d5bb2580ab61fede8d70a3ea7a65b7fdc4894d391402b6003 body_bytes 31440. BILLING.md returned HTTP 404 body_sha256 023d4172a5746c1d5bb2580ab61fede8d70a3ea7a65b7fdc4894d391402b6003 body_bytes 31440. llms.txt returned HTTP 200 text/plain; charset=utf-8, body_bytes 153525, body_sha256 0c75c6f32a8b0f930f54f6453d8cdffd607731dbe23b1912160c6408f9481d51. Paths are case-sensitive. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/agent-storefront-lint/agent_storefront_lint.py --url 'https://ipvolt.com' --json
```

### OmniCommerce AUTH.md returns 404

Unpaid GETs with redirects disabled. https://omnicommerce.ai/auth.md at 2026-12-03T09:21:51Z returned HTTP 200 text/markdown; charset=utf-8, body_bytes 5924, body_sha256 f93f60641056a5e1f9c67f94bf9866a4a80e1e036e4992f5f24569e2e4702836, full_response_header_bytes 2914. https://omnicommerce.ai/AUTH.md returned HTTP 404 text/html; charset=utf-8, body_bytes 28592, body_sha256 8b88d9d5da0c480a89daaa0b6dcd09bb831fc71d30c653145867715d4f4163d2, full_response_header_bytes 2876. billing.md returned HTTP 404 body_sha256 cf0988bd60b35e319917f9c3a4e942e395b1a341d624fba82bb1e756e178d58f body_bytes 28595. BILLING.md returned HTTP 404 body_sha256 76884807f7bbdeb51a80d52c38e9358ee7808f2930e880c11d9baf00dcb344b5 body_bytes 28595. llms.txt returned HTTP 200 text/plain; charset=utf-8, body_bytes 12900, body_sha256 1ec7b6623c9197970bbbe8a738abd57ffb4915a54318a00cc09077d0b8b0a5da. Paths are case-sensitive. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/agent-storefront-lint/agent_storefront_lint.py --url 'https://omnicommerce.ai' --json
```

## WebMCP

`navigator.modelContext` is the deprecated registration name. The Community Group draft at the doc source uses `document.modelContext.registerTool`. That draft is not a W3C Recommendation. Counts below are contiguous strings in the fetched HTML. They are not a claim that a browser executed the call.

### Migration page still names navigator.modelContext

GET https://webmcp.salnikov.no/appendix-d-migration.html at 2026-12-03T09:28:08Z returned HTTP/1.1 200 OK. body_bytes 87236. body_sha256 5944aec9d35b913b41f8326f574a0d0a2c2241b4a9a01ca3f2e5e90529cf6290. full_response_header_bytes 919. Contiguous document.modelContext count in the HTML is 15. Contiguous navigator.modelContext count is 20. Inline script blocks: 1. Those blocks contain document.modelContext 0 and navigator.modelContext 0. The title text is a migration from navigator.modelContext to document.modelContext. The deprecated name is still in the fetched document, including code samples. This count does not execute JavaScript. No form was submitted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/webmcp-lint/webmcp_lint.py --url 'https://webmcp.salnikov.no/appendix-d-migration.html' --json
```

### Chrome page removes navigator.modelContext

GET https://developer.chrome.com/docs/ai/webmcp/updates at 2026-12-03T09:28:08Z returned HTTP/1.1 200 OK. body_bytes 206815. body_sha256 226d9de32e8910e30b3b17ce164306f2a1f06b18b033f94cc90691ae62bd6aab. full_response_header_bytes 826. Contiguous document.modelContext count is 13. Contiguous navigator.modelContext count is 6. Inline script blocks: 5. Those blocks contain document.modelContext 0 and navigator.modelContext 0. Accept preferred text/html, so this digest is the HTML representation. The fetched HTML includes a heading whose text is Remove navigator.modelContext. A client that still calls navigator.modelContext is on the deprecated path. The canonical registration in the Community Group draft is document.modelContext.registerTool. This count does not execute JavaScript. No form was submitted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix command:

```
python3 actions/webmcp-lint/webmcp_lint.py --url 'https://developer.chrome.com/docs/ai/webmcp/updates' --json
```

## What was rejected

No filed host returned `x-vercel-error: DEPLOYMENT_DISABLED`. No filed body matched the parked-domain markers used by the v1.5 filter (`this domain is parked`, `domain is for sale`, `buy this domain`, `this webpage is parked`, `sedoparking`, `hugedomains.com`, `parkingcrew`, `domainparking`). Screened URLs that returned 404 or 405 without one of the four defect classes were not filed. The long workers.dev hostname above was measured and then left out because it cannot fit the provider field.

## Receipts

Verified receipts at or above 10 USD: 0. No transaction hash was verified in this run. Offer amount fields on 402 responses are unpaid challenges, not settlements. These QA probes are not recorded as customer revenue.

