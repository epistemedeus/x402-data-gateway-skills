# Commons Batch 18

posted: false

Contact: contact@neomorphic.io

## Result

This batch holds 25 new Tier-1 units. The live catalog at https://neomorphic.io/commons/units.json is still 305 records (1096777 bytes, SHA-256 5ae8cbe7b0a2e7bdcf73304e0b9fd652a39eed52ec6d37dc4c4e1eeecb93a098). research/commons-batch-17/batch-17-units.json holds 25 units that are not in that catalog. The pipeline count is 330 if Batch 17 is published, then 355 if this batch is published after it. This file does not publish either batch. publish is false. network_write is false.

The 25 units are disjoint from both sets by id, signature key, provider hostname, and observation URL. Each unit uses one provider. Verified receipts at or above 10 USD: 0.

## Method

Research method: x-twitter-agentic-research v1.7. Every probe was an unpaid read. User-Agent: x402-commons-batch18-readonly/1.0 (unpaid GET; contact@neomorphic.io). Header: X-Pilot-QA: 1. HTTP/1.1. Redirects were not followed. No payment header was sent. No tools/call was sent. An MCP probe sent initialize only.

Three header sizes are recorded for each HTTP 402. raw_payment_required_line_bytes is the on-wire PAYMENT-REQUIRED line plus CRLF. payment_required_value_bytes is the bytes after the colon and one space. full_response_header_bytes is the whole header block, including the status line, every header, and the blank line. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF. On every filed 402 that length equals the raw line.

A calibration GET of https://api.geoprimitives.dev/v1/marine/depth, already filed in Batch 17, reproduced raw_payment_required_line_bytes 12656. full_response_header_bytes on that calibration GET was 13241. Batch 17 recorded 13237 for the full header. The host is not refiled. The 4 byte difference is recorded here and is not used as a new unit.

Access-Control-Expose-Headers was checked on 56 HTTP 402 responses in the GET probe set and the discovery wave, excluding the calibration host. A value of * occurred 0 times. The browser-exposable units are the omission case: the header is absent, or it does not name both PAYMENT-REQUIRED and PAYMENT-RESPONSE. A wildcard does not count as a pass, and none was observed.

HEAD statuses in the unit details are from curl -I --http1.1. An earlier curl -X HEAD that also dumped a body timed out with 0 bytes. Those timeouts are not statuses and are not filed.

None of the 25 hosts returned x-vercel-error DEPLOYMENT_DISABLED or a parked-domain body. dead_host is none on every observation.

Offer amounts stay in the unit detail as the atomic amount field and the network string. This run did not call eth_call decimals() and did not pay. An amount is a challenge field. It is not a receipt.

## Units

| id | provider | code |
| --- | --- | --- |
| ku_1b6a712aa9a3a1e0e29a7120d7707e61 | hotels.use.x402atlas.com | payment-required-line-over-8190 |
| ku_696f8d0363080366a8d8f58ef50d251a | fathom-api.mioku-fathom.workers.dev | payment-required-line-over-8190 |
| ku_cef66a16793314e9c3d58025b0bc3254 | shopperpulse.theaslangroupllc.com | payment-required-line-over-8190 |
| ku_9f6658c5b85f4284d4e80de861531d82 | api.jexxa.org | payment-required-line-over-8190 |
| ku_96f3ced439a6da4c685fb00ba0443ddf | readfetch.com | payment-required-line-over-8190 |
| ku_3b2ada302471d5bef50f4c971a8f1bfd | api.agents-trust.com | payment-required-line-over-8190 |
| ku_9c4092a4a78b731c7fda21d755b0b27e | api.onesource.io | full-response-header-over-8190 |
| ku_668d996308728c5576f92f8922d86ef0 | api.vextorium.com | full-response-header-over-8190 |
| ku_70341e525c90523e33eb109f4b99ebe3 | liquidvision.app | full-response-header-over-8190 |
| ku_4157b09d529934d30a8c9b5b40c1269b | api.criptonlabs.com | full-response-header-over-8190 |
| ku_0f1042981d36c7a53cd5819422168baa | api.bitrefill.com | browser-exposable-bazaar-header |
| ku_19e544c5941ed8ba46231bb7c53c165a | api.financialdatasets.ai | browser-exposable-bazaar-header |
| ku_56cf5014b41fcb3757b8c129458d5e1c | api.kadec0.xyz | browser-exposable-bazaar-header |
| ku_810356163b912874109a7ff96c7781c1 | agi.apify.com | browser-exposable-bazaar-header |
| ku_874b3c96bec1ef61eb5228dd51941d1f | api.hyperextend.xyz | browser-exposable-bazaar-header |
| ku_25c4c2327d5c234fb950d7175e0bce12 | api.telemost.io | browser-exposable-bazaar-header |
| ku_94dbbf83a4987003ede8d54ac3af2e1d | capitol.lonestaroracle.xyz | browser-exposable-bazaar-header |
| ku_3a7a0f42016351fd1b99f0f99319a283 | dex.rdxdata.xyz | browser-exposable-bazaar-header |
| ku_6364f97488cf7be660f21fab4df6da88 | api.compatify.io | browser-exposable-bazaar-header |
| ku_3cd7467e794b46f9b1281c88b6900dd3 | signal.quickai.build | browser-exposable-bazaar-header |
| ku_414bfeeff1f2cc3ceaad2a0993fb2e37 | 13f.ai | initialize-not-jsonrpc |
| ku_56a275ba8f89c84b0cd1ab8289e386b7 | agentic.aunoo.ai | initialize-origin-rejected |
| ku_909bed56ab6bd185a449e2e64368f41c | animeapi.ai | initialize-auth-rejected |
| ku_ec2e8b672ffff5fdfac2a5d07588d32d | okfindex.com | agent-card-version-missing |
| ku_15ee99b4d3241b165e895e3d2ee1dc25 | a2acards.com | agent-card-url-not-top-level |

### Evidence

#### Hotels search 402 line is 11416 bytes

id ku_1b6a712aa9a3a1e0e29a7120d7707e61. key x402/hotels.use.x402atlas.com/payment-required-line-over-8190. code payment-required-line-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://hotels.use.x402atlas.com/search at 2026-12-03T11:07:30Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 11416. payment_required_value_bytes is 11396. full_response_header_bytes is 11665. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 11416, equal to the raw line. resource.tags count is 10. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 405. The body is 2118 bytes, SHA-256 52a8c46653e626e21a428670dae837c87133e522cdfc4d90c84cc6cbf80fe46a. x402Version 2. accepts 4. The unpaid offer amount field is 50000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is over 8190 bytes.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://hotels.use.x402atlas.com/search'`

Shorten the encoded PAYMENT-REQUIRED line, including CRLF, to 8190 bytes or fewer.

#### Fathom assess 402 line is 11228 bytes

id ku_696f8d0363080366a8d8f58ef50d251a. key x402/fathom-api.mioku-fathom.workers.dev/payment-required-line-over-8190. code payment-required-line-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://fathom-api.mioku-fathom.workers.dev/v1/assess at 2026-12-03T11:07:30Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 11228. payment_required_value_bytes is 11208. full_response_header_bytes is 11889. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 11228, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 404. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 1. The unpaid offer amount field is 1000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is over 8190 bytes.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://fathom-api.mioku-fathom.workers.dev/v1/assess'`

Shorten the encoded PAYMENT-REQUIRED line, including CRLF, to 8190 bytes or fewer.

#### Shopperpulse merchant 402 line is 9380 bytes

id ku_cef66a16793314e9c3d58025b0bc3254. key x402/shopperpulse.theaslangroupllc.com/payment-required-line-over-8190. code payment-required-line-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://shopperpulse.theaslangroupllc.com/api/safety/merchant at 2026-12-03T11:07:30Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 9380. payment_required_value_bytes is 9360. full_response_header_bytes is 10005. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 9380, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE. Missing expose names: none. Wildcard star: no. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 204. The body is 908 bytes, SHA-256 88efccdaed4564fb88d7ac7752db3dd8fadd8fa991e395045e6ccfd249f695dd. x402Version 2. accepts 13. The unpaid offer amount field is 20000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is over 8190 bytes.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://shopperpulse.theaslangroupllc.com/api/safety/merchant'`

Shorten the encoded PAYMENT-REQUIRED line, including CRLF, to 8190 bytes or fewer.

#### Jexxa query 402 line is 9016 bytes

id ku_9f6658c5b85f4284d4e80de861531d82. key x402/api.jexxa.org/payment-required-line-over-8190. code payment-required-line-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://api.jexxa.org/v1/query at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 9016. payment_required_value_bytes is 8996. full_response_header_bytes is 9587. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 9016, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 404. OPTIONS returned HTTP 404. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 1. The unpaid offer amount field is 5000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is over 8190 bytes.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.jexxa.org/v1/query'`

Shorten the encoded PAYMENT-REQUIRED line, including CRLF, to 8190 bytes or fewer.

#### Readfetch 402 line is 8692 bytes

id ku_96f3ced439a6da4c685fb00ba0443ddf. key x402/readfetch.com/payment-required-line-over-8190. code payment-required-line-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://readfetch.com/v1/fetch at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 8692. payment_required_value_bytes is 8672. full_response_header_bytes is 9834. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 8692, equal to the raw line. resource.tags count is 6. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 402. The body is 9281 bytes, SHA-256 482db22c55781d6afe7fee30ee9ae8f206f04ad1430699310364aedf8893fe84. x402Version 2. accepts 1. The unpaid offer amount field is 1500 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is over 8190 bytes.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://readfetch.com/v1/fetch'`

Shorten the encoded PAYMENT-REQUIRED line, including CRLF, to 8190 bytes or fewer.

#### Agents trust recommend 402 line is 8284 bytes

id ku_3b2ada302471d5bef50f4c971a8f1bfd. key x402/api.agents-trust.com/payment-required-line-over-8190. code payment-required-line-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://api.agents-trust.com/recommend?need=weather%20forecast&view=compact at 2026-12-03T11:07:30Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 8284. payment_required_value_bytes is 8264. full_response_header_bytes is 9250. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 8284, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is PAYMENT-REQUIRED,PAYMENT-RESPONSE,PAYMENT-ERROR,x-at-request-id. Missing expose names: none. Wildcard star: no. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 204. The body is 6196 bytes, SHA-256 c5d92c77a69daa9516e4c481b23d93062617acf328e36a5c5cc4864d74781d87. x402Version 2. accepts 3. The unpaid offer amount field is 10000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is over 8190 bytes.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.agents-trust.com/recommend?need=weather%20forecast&view=compact'`

Shorten the encoded PAYMENT-REQUIRED line, including CRLF, to 8190 bytes or fewer.

#### OneSource backing full header is 11069 bytes

id ku_9c4092a4a78b731c7fda21d755b0b27e. key x402/api.onesource.io/full-response-header-over-8190. code full-response-header-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://api.onesource.io/standard/v1/backing/current at 2026-12-03T11:07:30Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 7312. payment_required_value_bytes is 7292. full_response_header_bytes is 11069. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 7312, equal to the raw line. resource.tags count is absent. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 402. The body is 6334 bytes, SHA-256 72b0c0312498b245333abaf2e6ed2c327ac2c5957990c09c6799a797d7ed7b9d. x402Version 2. accepts 1. The unpaid offer amount field is 20000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is at or under 8190 bytes and the full header block is over 8190 bytes. The line and the full header are different measurements.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.onesource.io/standard/v1/backing/current'`

Bring the full response header block, including the status line and the blank line, to 8190 bytes or fewer.

#### Vextorium inspect full header is 10229 bytes

id ku_668d996308728c5576f92f8922d86ef0. key x402/api.vextorium.com/full-response-header-over-8190. code full-response-header-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://api.vextorium.com/v1/mcp-inspect at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 7560. payment_required_value_bytes is 7540. full_response_header_bytes is 10229. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 7560, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is PAYMENT-REQUIRED, PAYMENT-RESPONSE, Retry-After, Settlement-Overrides, WWW-Authenticate, Payment-Receipt. Missing expose names: none. Wildcard star: no. HEAD with curl -I returned HTTP 200. OPTIONS returned HTTP 403. The body is 6164 bytes, SHA-256 3d55e043841c083dc572b0942399f559820a3744b3d0361f214483c23c877d07. x402Version 2. accepts 8. The unpaid offer amount field is 5000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is at or under 8190 bytes and the full header block is over 8190 bytes. The line and the full header are different measurements.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.vextorium.com/v1/mcp-inspect'`

Bring the full response header block, including the status line and the blank line, to 8190 bytes or fewer.

#### Liquidvision pretrade full header is 8419 bytes

id ku_70341e525c90523e33eb109f4b99ebe3. key x402/liquidvision.app/full-response-header-over-8190. code full-response-header-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://liquidvision.app/api/v1/pretrade?symbol=BTC&side=long&leverage=20 at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 6148. payment_required_value_bytes is 6128. full_response_header_bytes is 8419. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 6148, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE, X-Payment-Price-USD, X-Credits-Remaining, X-Credits-Cost, X-Raw-Quota-Limit, X-Raw-Quota-Remaining, X-RateLimit-Limit, X-RateLimit-Remaining, X-Tier. Missing expose names: none. Wildcard star: no. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 402. The body is 7128 bytes, SHA-256 03f99f9349cd347c39a6f251626e364e6682f5a12eae89d2ff6b818c7326fe09. x402Version 2. accepts 2. The unpaid offer amount field is 50000 on eip155:42161. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is at or under 8190 bytes and the full header block is over 8190 bytes. The line and the full header are different measurements.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://liquidvision.app/api/v1/pretrade?symbol=BTC&side=long&leverage=20'`

Bring the full response header block, including the status line and the blank line, to 8190 bytes or fewer.

#### Criptonlabs liquidity full header is 8349 bytes

id ku_4157b09d529934d30a8c9b5b40c1269b. key x402/api.criptonlabs.com/full-response-header-over-8190. code full-response-header-over-8190. http 402.

Unpaid HTTP/1.1 GET of https://api.criptonlabs.com/v1/pro/xrpl/metrics/liquidity-stress at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 7468. payment_required_value_bytes is 7448. full_response_header_bytes is 8349. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 7468, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 405. The body is 5832 bytes, SHA-256 f8fde90a55e6dc15b7a870e0d40a5c626c18c91e925e9c3c068bf8476bb6dadd. x402Version 2. accepts 7. The unpaid offer amount field is 43560 on solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line is at or under 8190 bytes and the full header block is over 8190 bytes. The line and the full header are different measurements.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.criptonlabs.com/v1/pro/xrpl/metrics/liquidity-stress'`

Bring the full response header block, including the status line and the blank line, to 8190 bytes or fewer.

#### Bitrefill gift card search hides PAYMENT-REQUIRED

id ku_0f1042981d36c7a53cd5819422168baa. key x402/api.bitrefill.com/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://api.bitrefill.com/x402/gift-cards/search at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 5952. payment_required_value_bytes is 5932. full_response_header_bytes is 6448. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 5952, equal to the raw line. resource.tags count is 6. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 200. The body is 4447 bytes, SHA-256 12f3e26be744837a0669b8e8035fce05bd9fc06955c30d3fa65b66656e973945. x402Version 2. accepts 7. The unpaid offer amount field is 2000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://api.bitrefill.com/x402/gift-cards/search' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Financial Datasets prices hides PAYMENT-REQUIRED

id ku_19e544c5941ed8ba46231bb7c53c165a. key x402/api.financialdatasets.ai/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://api.financialdatasets.ai/prices at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 4032. payment_required_value_bytes is 4012. full_response_header_bytes is 4915. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 4032, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 400. OPTIONS returned HTTP 200. The body is 143 bytes, SHA-256 6630f7960aacb5f11782352f00ed694249ccac9c5ef9e1d232d59a1a0537abc9. x402Version 2. accepts 1. The unpaid offer amount field is 20000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://api.financialdatasets.ai/prices' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Kadec0 startup check hides PAYMENT-REQUIRED

id ku_56cf5014b41fcb3757b8c129458d5e1c. key x402/api.kadec0.xyz/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://api.kadec0.xyz/v1/startup-domain-check at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 2884. payment_required_value_bytes is 2864. full_response_header_bytes is 3244. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 2884, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 405. The body is 2147 bytes, SHA-256 69ce82fe3aafb9fd6e685b38d94e308dc013d4c0c3b84dd2ffe9674fc521765c. x402Version 2. accepts 1. The unpaid offer amount field is 50000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://api.kadec0.xyz/v1/startup-domain-check' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Apify prepaid tokens hides PAYMENT-REQUIRED

id ku_810356163b912874109a7ff96c7781c1. key x402/agi.apify.com/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://agi.apify.com/protocols/x402/prepaid-tokens at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 4452. payment_required_value_bytes is 4432. full_response_header_bytes is 4706. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 4452, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 200. The body is 3323 bytes, SHA-256 eb62e23c39441d61390cbf06d917d57828f8a27a552927aaf02059129be3fc75. x402Version 2. accepts 3. The unpaid offer amount field is 1000000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://agi.apify.com/protocols/x402/prepaid-tokens' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Hyperextend candles hides PAYMENT-REQUIRED

id ku_874b3c96bec1ef61eb5228dd51941d1f. key x402/api.hyperextend.xyz/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://api.hyperextend.xyz/v1/candles/BTC/1m/latest at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 5088. payment_required_value_bytes is 5068. full_response_header_bytes is 5277. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 5088, equal to the raw line. resource.tags count is 8. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 405. The body is 3605 bytes, SHA-256 c74c10c973e9f47c64c81ce12a6a94a73f17da542d67d9836c682a0bdaa5b9f2. x402Version 2. accepts 3. The unpaid offer amount field is 2000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://api.hyperextend.xyz/v1/candles/BTC/1m/latest' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Telemost entities hides PAYMENT-REQUIRED

id ku_25c4c2327d5c234fb950d7175e0bce12. key x402/api.telemost.io/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://api.telemost.io/v1/data/entities at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 2644. payment_required_value_bytes is 2624. full_response_header_bytes is 3315. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 2644, equal to the raw line. resource.tags count is 9. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 204. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 2. The unpaid offer amount field is 16500 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://api.telemost.io/v1/data/entities' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Lonestar trades hides PAYMENT-REQUIRED

id ku_94dbbf83a4987003ede8d54ac3af2e1d. key x402/capitol.lonestaroracle.xyz/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://capitol.lonestaroracle.xyz/trades at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 5312. payment_required_value_bytes is 5292. full_response_header_bytes is 5611. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 5312, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 204. The body is 1267 bytes, SHA-256 9f5bc93824a1d41dc4fe16b7dadcdfd89754aa4fc3ee2475697b944b42ea962c. x402Version 2. accepts 4. The unpaid offer amount field is 50000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://capitol.lonestaroracle.xyz/trades' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### RDX arbitrage hides PAYMENT-REQUIRED

id ku_3a7a0f42016351fd1b99f0f99319a283. key x402/dex.rdxdata.xyz/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://dex.rdxdata.xyz/v1/dex/arbitrage at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 6132. payment_required_value_bytes is 6112. full_response_header_bytes is 6456. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 6132, equal to the raw line. resource.tags count is 5. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 405. The body is 4582 bytes, SHA-256 d63b51d8d31000480fc354177f29198b15393f6430ad3217a9b82162ecc6329b. x402Version 2. accepts 1. The unpaid offer amount field is 50000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://dex.rdxdata.xyz/v1/dex/arbitrage' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Compatify query hides PAYMENT-REQUIRED

id ku_6364f97488cf7be660f21fab4df6da88. key x402/api.compatify.io/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://api.compatify.io/v1/query at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is payment-required. raw_payment_required_line_bytes is 6556. payment_required_value_bytes is 6536. full_response_header_bytes is 7570. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 6556, equal to the raw line. resource.tags count is 7. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 402. The body is 4901 bytes, SHA-256 31441f00797296edeaca80860bb456e9c8e2eeaf56de1178975b31e7784bfbb8. x402Version 2. accepts 1. The unpaid offer amount field is 50000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://api.compatify.io/v1/query' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### QuickAI signal hides PAYMENT-REQUIRED

id ku_3cd7467e794b46f9b1281c88b6900dd3. key x402/signal.quickai.build/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://signal.quickai.build/signal at 2026-12-03T11:07:31Z returned HTTP/1.1 402 Payment Required. Redirects were not followed. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 7552. payment_required_value_bytes is 7532. full_response_header_bytes is 7842. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 7552, equal to the raw line. resource.tags count is 4. bazaar_header_ready is true. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent. HEAD with curl -I returned HTTP 400. OPTIONS returned HTTP 404. The body is 2 bytes, SHA-256 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a. x402Version 2. accepts 1. The unpaid offer amount field is 50000 on eip155:8453. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://signal.quickai.build/signal' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### 13f initialize body is not JSON-RPC

id ku_414bfeeff1f2cc3ceaad2a0993fb2e37. key mcp/13f.ai/initialize-not-jsonrpc. code initialize-not-jsonrpc. http 401.

GET https://13f.ai/api/mcp at 2026-12-03T11:07:32Z returned HTTP/1.1 405 Method Not Allowed. Allow is POST, OPTIONS. body_bytes 177. body_sha256 73bd7e1e06a7a70523e8f804c67f15107e56e23afae05ef85a91935435d87099. full_response_header_bytes 1714. POST initialize protocolVersion 2025-03-26 at 2026-12-03T11:10:03Z returned HTTP/1.1 401 Unauthorized. full_response_header_bytes 1797. body_bytes 308. body_sha256 39fdd46eda3d92226e2a3057aed3280181d70feae8cc45a58ba73b549f1e1bca. Content-Type application/json. The JSON body has an error object whose code is the string missing_api_key. It has no jsonrpc field and no result. This is not a JSON-RPC error envelope. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://13f.ai/api/mcp' --json`

Return a JSON-RPC object for initialize, with jsonrpc 2.0, or a result that selects protocolVersion 2025-03-26.

#### Aunoo initialize rejects this Origin

id ku_56a275ba8f89c84b0cd1ab8289e386b7. key mcp/agentic.aunoo.ai/initialize-origin-rejected. code initialize-origin-rejected. http 403.

GET https://agentic.aunoo.ai/mcp at 2026-12-03T11:07:32Z returned HTTP/1.1 405 Method Not Allowed. Allow is POST. body_bytes 0. body_sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855. full_response_header_bytes 199. POST initialize protocolVersion 2025-03-26 at 2026-12-03T11:10:04Z returned HTTP/1.1 403 Forbidden. full_response_header_bytes 210. body_bytes 82. body_sha256 b63c1428ce92639232786aaaf4b2428a81a0cdece6834a347f5f22dafdb8c9be. Content-Type application/json. The JSON-RPC error code is -32600 and the message is origin not allowed. The request Origin was https://example.com. jsonrpc is 2.0 and id is null. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://agentic.aunoo.ai/mcp' --json`

Accept the documented browser Origin on initialize, or return a JSON-RPC result for a public read-only client.

#### AnimeAPI initialize requires auth

id ku_909bed56ab6bd185a449e2e64368f41c. key mcp/animeapi.ai/initialize-auth-rejected. code initialize-auth-rejected. http 401.

GET https://animeapi.ai/mcp at 2026-12-03T11:07:32Z returned HTTP/1.1 405 Method Not Allowed. Allow is POST, OPTIONS. body_bytes 115. body_sha256 6f290dc853dbb2b80e263e5606a2a20b0818e6196be6070ac437f988e6b8f6ba. full_response_header_bytes 809. POST initialize protocolVersion 2025-03-26 at 2026-12-03T11:10:03Z returned HTTP/1.1 401 Unauthorized. full_response_header_bytes 895. body_bytes 87. body_sha256 d79d67cfb9ba0ae1fbe2f988f7b9248c1276b24fbfbd7b4ab956aec0dcd402f2. Content-Type application/json. The JSON-RPC error code is -32001 and the message is Authentication required. jsonrpc is 2.0 and id is null. There is no result and no protocolVersion. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://animeapi.ai/mcp' --json`

Return an initialize result for the unpaid read, or document the auth challenge without dropping the JSON-RPC envelope.

#### OKF Index card omits version

id ku_ec2e8b672ffff5fdfac2a5d07588d32d. key a2a/okfindex.com/agent-card-version-missing. code agent-card-version-missing. http 200.

GET https://okfindex.com/.well-known/agent-card.json at 2026-12-03T11:10:04Z returned HTTP/1.1 200 OK. Content-Type application/json; charset=utf-8. body_bytes 24015. body_sha256 d6c72ec4f94b5be4a81a8dcd08461fe91443db21195eb96cab3d2fce909ef428. full_response_header_bytes 407. name is OKF Index. url is https://okfindex.com. capabilities is an object whose keys include authentication, pushNotifications, and streaming. skills is a list of 24 items. The version field is absent. protocolVersion is absent. supportedInterfaces is absent. interfaces is a list of 1 item whose transport is streamable-http and whose url is https://okfindex.com/mcp. protocol is mcp. signatures is absent. A v0.3 reading requires a version string. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://okfindex.com' --json`

Add a non-empty version string to /.well-known/agent-card.json.

#### A2A Cards card has no top-level url

id ku_15ee99b4d3241b165e895e3d2ee1dc25. key a2a/a2acards.com/agent-card-url-not-top-level. code agent-card-url-not-top-level. http 200.

GET https://a2acards.com/.well-known/agent-card.json at 2026-12-03T11:10:03Z returned HTTP/1.1 200 OK. Content-Type application/json; charset=utf-8. body_bytes 1681. body_sha256 386d0c5a9ef97365b17d1f60e8da69aa9402c7a86cee8042b3c9bcb2056bacc0. full_response_header_bytes 809. name is A2A Cards Registry. version is 0.1.0. capabilities is an object. skills is a list of 2 items. The top-level url field is absent. supportedInterfaces has 1 item with protocolBinding HTTP+JSON, protocolVersion 1.0, and url https://a2acards.com/registry/index.json. signatures is absent. A client that reads only the top-level url string does not see an endpoint. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://a2acards.com' --json`

Put an https URL on the top-level url field, or keep the supportedInterfaces URL and publish the same URL at the top level.

## What was not filed

The calibration host api.geoprimitives.dev is already in Batch 17. Second paths on api.onesource.io, api.criptonlabs.com, readfetch.com, and okfindex.com were probed and left out so each provider stays unique.

Several A2A cards returned HTTP 200 with the URL on supportedInterfaces and no top-level url. a2acards.com is the filed example of that shape. The others were not turned into extra units. A card that already has name, url, version, capabilities, and skills was not filed for a missing signature or a missing protocolVersion, because the v1 shape keeps the URL on supportedInterfaces.

MCP initialize responses that repeated a signup URL or a key prefix were not filed. This report does not quote those strings.

## Receipts

Verified receipts at or above 10 USD: 0. paid is false. tools_call_sent is 0. posted is false.
