# Commons Batch 19

posted: false

Contact: contact@neomorphic.io

## Result

This batch holds 25 new Tier-1 units. The live catalog at https://neomorphic.io/commons/units.json was GET at 2026-12-03T12:18:55Z and held 330 records (1198203 bytes, SHA-256 62d7e8d1b6faaee98714bc387ed49961b6fc20995be249841abc8f586d3e9af3). Last-Modified was Thu, 03 Dec 2026 11:56:36 GMT. A later GET in this run, at 2026-12-03T12:50:46Z, returned the same byte count, the same SHA-256, and the same 330 records. research/commons-batch-18/batch-18-units.json holds 25 units that are not in that catalog. The pipeline count is 355 if Batch 18 is published, then 380 if this batch is published after it. This file does not publish either batch. publish is false. network_write is false.

The 25 candidates have distinct IDs, signature keys, providers, and primary observation URLs relative to the repository copies of Batch 17 and Batch 18. A shared standards citation is reference material. Full 330 seed ID disjointness: UNVERIFIED in the offline correction because the exact dated catalog response body was unavailable. The 330 observation and the conditional 355 and 380 source projections remain distinct.

## Method

Research method: x-twitter-agentic-research v1.8. Every probe was an unpaid read. User-Agent: x402-commons-batch19-readonly/1.0 (unpaid GET; contact@neomorphic.io). Header: X-Pilot-QA: 1. HTTP/1.1. Redirects were not followed. No payment header was sent. No tools/call was sent. An MCP probe sent initialize only, with protocolVersion 2025-03-26, Accept application/json and text/event-stream, and MCP-Protocol-Version 2025-03-26. A UCP probe was a GET of /.well-known/ucp. No checkout request was sent. x_posts_used_as_counts is 0. This run did not call X.

X-Pilot-QA: 1 marks synthetic QA traffic. These observations establish availability only. This file states no revenue total.

Three header sizes are recorded for each HTTP 402. raw_payment_required_line_bytes is the on-wire PAYMENT-REQUIRED line plus CRLF. payment_required_value_bytes is the bytes after the colon and one space. full_response_header_bytes is the header block after newline normalization to CRLF, including the status line, every header, and the blank line. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF. On every filed 402 that has a PAYMENT-REQUIRED line, that length equals the raw line. When the line is absent, both payment byte fields are recorded as absent.

Access-Control-Expose-Headers was checked on 147 distinct HTTP 402 responses in the discovery GET wave. A value of * occurred 0 times. The browser-exposable units are the omission case: the header is absent, or it does not name both PAYMENT-REQUIRED and PAYMENT-RESPONSE. A wildcard does not count as a pass, and none was observed. Access-Control-Allow-Origin * is a different header and is recorded on the unit when it was sent.

HEAD statuses in the unit details are from curl -I --http1.1. OPTIONS used Access-Control-Request-Method GET and Access-Control-Request-Headers payment-signature. Timeouts are not filed.

None of the 25 hosts returned x-vercel-error DEPLOYMENT_DISABLED or a parked-domain body. dead_host is none on every observation.

Offer amounts stay in the unit detail as the atomic amount field and the network string. This run did not call eth_call decimals() and did not pay. An amount is a challenge field. It is not a receipt. MPP challenge values and problem detail text are not copied. The record keeps the scheme, the value length, and the short problem code.

## Units

| id | provider | code |
| --- | --- | --- |
| ku_92d8943d26ee252620dd164abc117e90 | agents.tomba.io | mpp-challenge-not-exposed |
| ku_7e0d49a45b15c3076c1bad6725781063 | api.aisa.one | mpp-www-authenticate-payment-no-x402 |
| ku_2be233998e800dedde290fe8d09bdbd3 | mpp.api.agentmail.to | mpp-payment-challenge-cors-absent |
| ku_7b9a63838b4d0d80cd8c346a3dd9a8af | goflightlabs.mpp.tempo.xyz | mpp-402-without-payment-required-header |
| ku_a136d5d6a65ba97281c47b1b70a90ab1 | tako.com | mpp-401-receipt-required |
| ku_b5376f0fd6602f2bac9cfad5d6f21f05 | stableenrich.dev | mpp-x402-dual-challenge |
| ku_db99f8e2e6682a20f4da1f706a869c1d | www.farfetch.com | ucp-shopping-binding-empty |
| ku_43f95eb3cc5b88f5cc5a59f9747a2ca6 | www.ikea.com | ucp-profile-cors-absent |
| ku_ffd9e2d9cb6188ec459e9728519d7227 | www.sezane.com | ucp-profile-cors-absent |
| ku_a624a319e9a8d475716c4ccdc11f2946 | www.warbyparker.com | ucp-well-known-html |
| ku_d9dd0eee073671a471ca7506498e4c4a | www.revolve.com | ucp-well-known-html |
| ku_2b3f84feebcfdcd06665a1089b75082a | x402.glassnode.com | browser-exposable-bazaar-header |
| ku_ef14b515dcb4ca7745c4831c1d640ed8 | api.crawlwitness.com | browser-exposable-bazaar-header |
| ku_3ba9edc3fb3449f0e9ea3d2c2c1f6430 | crypto.apitoll.cloud | browser-exposable-bazaar-header |
| ku_387cf602b63fcfabeb2a95bb2d830a73 | gas.apitoll.cloud | browser-exposable-bazaar-header |
| ku_6ada62f6cbba059170514854365d1614 | proxy.suverse.io | browser-exposable-bazaar-header |
| ku_eccc2bddeef421d98e08f54ed6353b3d | seo.openverbs.com | browser-exposable-bazaar-header |
| ku_1855433c95a2983cc96fe48109a842b9 | gankdat.com | browser-exposable-bazaar-header |
| ku_e0bc4abeff317b5ba5eb755a934de44c | x402.cloudless.sh | browser-exposable-bazaar-header |
| ku_f3cacec87143fa5d12655294526863cf | api.alexein.ai | initialize-origin-rejected |
| ku_b173a94251307ee24063ce6dee810f70 | agentplaybooks.ai | initialize-auth-rejected |
| ku_2529f22106348ecfc0cf4b4964362ad7 | adkix.ai | initialize-not-jsonrpc |
| ku_318a122479ac60a5372b1f21390decf7 | a2a.strataigize.com | agent-card-url-not-top-level |
| ku_214f8741640fab4ffe7ab856b5e30bee | alion.io | agent-card-url-not-top-level |
| ku_80c6b5d431163ce3dd9cb2c8f54b6a92 | botsrated.com | agent-card-url-not-top-level |

### Evidence

#### Tomba email-count hides the Payment challenge

id ku_92d8943d26ee252620dd164abc117e90. key mpp/agents.tomba.io/mpp-challenge-not-exposed. code mpp-challenge-not-exposed. http 402.

Unpaid HTTP/1.1 GET of https://agents.tomba.io/email-count at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/problem+json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 1644. Access-Control-Allow-Origin is *. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate scheme is Payment. The challenge value is 762 bytes and is not copied here. The problem code is payment_required. The body payment amount field is 0.00312 and the currency field is USDC. That amount is a challenge price, not a receipt. An x402 client looking for a PAYMENT-REQUIRED line does not get one. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 402. The body is 2790 bytes, SHA-256 4bd0488a12bad9cea45e3b2c391ef2a1454100327bdacadd9421d61ba9d35a78. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://agents.tomba.io/email-count'`

Name WWW-Authenticate in Access-Control-Expose-Headers when Access-Control-Allow-Origin is *, or also send a PAYMENT-REQUIRED header for x402 clients.

#### AISA Airbnb search has no PAYMENT-REQUIRED line

id ku_7e0d49a45b15c3076c1bad6725781063. key mpp/api.aisa.one/mpp-www-authenticate-payment-no-x402. code mpp-www-authenticate-payment-no-x402. http 402.

Unpaid HTTP/1.1 GET of https://api.aisa.one/apis/v1/airbnb/search at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/problem+json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 1856. Access-Control-Allow-Origin echoed the probe Origin https://example.com. Access-Control-Expose-Headers is present. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate scheme is Payment. The challenge value is 708 bytes and is not copied here. The problem type is https://mpp.dev/errors/payment-required. The problem detail text is not copied. HEAD with curl -I returned HTTP 401. OPTIONS returned HTTP 204. The body is 205 bytes, SHA-256 34c27481845bfd0bc2d079b272a2aa77856db986114bab04c6535565ffd53611. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://api.aisa.one/apis/v1/airbnb/search'`

Send a PAYMENT-REQUIRED header when an x402 client is expected, and name WWW-Authenticate in Access-Control-Expose-Headers.

#### AgentMail inboxes omit CORS on the Payment challenge

id ku_2be233998e800dedde290fe8d09bdbd3. key mpp/mpp.api.agentmail.to/mpp-payment-challenge-cors-absent. code mpp-payment-challenge-cors-absent. http 402.

Unpaid HTTP/1.1 GET of https://mpp.api.agentmail.to/v0/inboxes at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 1381. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate scheme is Payment. The challenge value is 381 bytes and is not copied here. The problem type is https://paymentauth.org/problems/payment-required. The problem detail text is not copied. HEAD with curl -I returned HTTP 404. OPTIONS returned HTTP 204. The body is 192 bytes, SHA-256 f5b17698dd8b0d2c3854d991ae57f0f04f36090aa14d0cabe71e54c816229a83. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://mpp.api.agentmail.to/v0/inboxes'`

Send Access-Control-Allow-Origin on the 402 and expose WWW-Authenticate if a browser client must read the Payment challenge.

#### GoFlightLabs flights 402 has no PAYMENT-REQUIRED line

id ku_7b9a63838b4d0d80cd8c346a3dd9a8af. key mpp/goflightlabs.mpp.tempo.xyz/mpp-402-without-payment-required-header. code mpp-402-without-payment-required-header. http 402.

Unpaid HTTP/1.1 GET of https://goflightlabs.mpp.tempo.xyz/flights at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/problem+json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 3012. Access-Control-Allow-Origin is *. Access-Control-Expose-Headers is present. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate scheme is Payment. The challenge value is 1984 bytes and is not copied here. The problem type is https://paymentauth.org/problems/payment-required. The problem detail text is not copied. A browser that can read the expose list can read WWW-Authenticate and still has no x402 offer. HEAD with curl -I returned HTTP 404. OPTIONS returned HTTP 204. The body is 389 bytes, SHA-256 7ba8a98ed86574fccbb7e7f3ba812e993d3fcb0239d008a4b0c869dda7152008. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://goflightlabs.mpp.tempo.xyz/flights'`

Send a PAYMENT-REQUIRED header when an x402 client is expected. Keep WWW-Authenticate for MPP clients.

#### Tako report status returns 401 receipt_required

id ku_a136d5d6a65ba97281c47b1b70a90ab1. key mpp/tako.com/mpp-401-receipt-required. code mpp-401-receipt-required. http 401.

Unpaid HTTP/1.1 GET of https://tako.com/api/mpp/v1/reports/status at 2026-12-03T12:33:07Z returned HTTP/1.1 401 Unauthorized. Content-Type application/problem+json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 1105. Access-Control-Allow-Origin is *. Access-Control-Expose-Headers is present. It names payment-required and payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. The expose list names Payment-Required and WWW-Authenticate, and neither of those header lines is on this response. The problem detail text is not copied. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 204. The body is 232 bytes, SHA-256 ce4398a2c5b6593a9bb463199d86b0666b5b702f52db4fc9fc062560fd337df4. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://tako.com/api/mpp/v1/reports/status'`

On receipt_required, send WWW-Authenticate with the Payment scheme, or document why the 401 has no challenge.

#### StableEnrich sends MPP and x402 challenges together

id ku_b5376f0fd6602f2bac9cfad5d6f21f05. key mpp/stableenrich.dev/mpp-x402-dual-challenge. code mpp-x402-dual-challenge. http 402.

Unpaid HTTP/1.1 GET of https://stableenrich.dev/api/google-maps/place-details/full at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/json. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 2288. payment_required_value_bytes is 2268. full_response_header_bytes is 3534. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 2288, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate scheme is Payment. The challenge value is 382 bytes and is not copied here. x402Version 2. accepts 2. resource.tags count is 1. bazaar_header_ready is true. The unpaid offer amount field is 50000 on eip155:8453. That amount is a challenge field, not a receipt. Both byte counters are at or under 8190, so the browser failure is the missing CORS and expose list, not the line length. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 204. The body is 0 bytes, SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://stableenrich.dev/api/google-maps/place-details/full'`

Choose one challenge header for the unpaid 402, and name that header in Access-Control-Expose-Headers.

#### Farfetch UCP shopping binding is an empty list

id ku_db99f8e2e6682a20f4da1f706a869c1d. key payments-platform/www.farfetch.com/ucp-shopping-binding-empty. code ucp-shopping-binding-empty. http 200.

Unpaid HTTP/1.1 GET of https://www.farfetch.com/.well-known/ucp at 2026-12-03T12:33:17Z returned HTTP/1.1 200 OK. Content-Type application/json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 1946. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. The body is 92 bytes and the only top-level key is ucp. ucp.services.dev.ucp.shopping is an empty list, so the binding has no version, spec, transport, schema, or endpoint. ucp.capabilities is an empty object. The payment_handlers key is absent. supported_versions is absent. No checkout request was sent. The body is 92 bytes, SHA-256 19efd2f7e9fce6560850bddf79639fbc57eb623c46c906977b235c6b9a3c133b. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://www.farfetch.com/.well-known/ucp'`

Publish a shopping service binding with version, spec, transport, schema, and endpoint, and send Access-Control-Allow-Origin.

#### IKEA UCP profile omits Access-Control-Allow-Origin

id ku_43f95eb3cc5b88f5cc5a59f9747a2ca6. key payments-platform/www.ikea.com/ucp-profile-cors-absent. code ucp-profile-cors-absent. http 200.

Unpaid HTTP/1.1 GET of https://www.ikea.com/.well-known/ucp at 2026-12-03T12:33:07Z returned HTTP/1.1 200 OK. Content-Type application/json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 980. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. ucp.version is 2026-04-08. payment_handlers is an object with 1 entry. services names dev.ucp.shopping on mcp and on rest, and each recorded binding has version, spec, schema, and endpoint. capabilities has 2 entries. signing_keys is present and keys is absent. supported_versions is absent. This run did not open the mcp endpoint and did not call checkout. The body is 2719 bytes, SHA-256 43db4204eeebc328808e27fb7fbcd68c2e4960d071fe043a54d46014e8411777. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://www.ikea.com/.well-known/ucp'`

Send Access-Control-Allow-Origin on /.well-known/ucp so a browser can read the profile. Discovery does not need a checkout call.

#### Sezane UCP profile omits Access-Control-Allow-Origin

id ku_ffd9e2d9cb6188ec459e9728519d7227. key payments-platform/www.sezane.com/ucp-profile-cors-absent. code ucp-profile-cors-absent. http 200.

Unpaid HTTP/1.1 GET of https://www.sezane.com/.well-known/ucp at 2026-12-03T12:33:07Z returned HTTP/1.1 200 OK. Content-Type application/json. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 587. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. ucp.version is 2026-01-23. payment_handlers is an empty object. The one REST shopping binding has version, spec, schema, and endpoint https://api.sezane.com/ucp/v1. A checkout capability is named and was not called. supported_versions is absent. signing_keys is absent. The body is 691 bytes, SHA-256 840351c7793591502012a177b21e622f5fa855a2c3cd116b2a4f338b909317b9. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://www.sezane.com/.well-known/ucp'`

Send Access-Control-Allow-Origin on /.well-known/ucp so a browser can read the profile. Discovery does not need a checkout call.

#### Warby Parker well-known UCP path returns HTML

id ku_a624a319e9a8d475716c4ccdc11f2946. key payments-platform/www.warbyparker.com/ucp-well-known-html. code ucp-well-known-html. http 200.

Unpaid HTTP/1.1 GET of https://www.warbyparker.com/.well-known/ucp at 2026-12-03T12:33:07Z returned HTTP/1.1 200 OK. Content-Type text/html; charset=utf-8. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 3733. Access-Control-Allow-Origin is *. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. The response is an HTML document, not a JSON profile. No checkout request was sent. The body is 179582 bytes, SHA-256 c6c0f10050e5cebdf5b2d5bbef61c2b9b53ad4b8575bb99556e36fe0cc5ef114. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://www.warbyparker.com/.well-known/ucp'`

Serve the UCP profile as application/json at /.well-known/ucp. An HTML document at that path is not a profile.

#### Revolve well-known UCP path returns HTML

id ku_d9dd0eee073671a471ca7506498e4c4a. key payments-platform/www.revolve.com/ucp-well-known-html. code ucp-well-known-html. http 200.

Unpaid HTTP/1.1 GET of https://www.revolve.com/.well-known/ucp at 2026-12-03T12:33:07Z returned HTTP/1.1 200 OK. Content-Type text/html;charset=UTF-8. The PAYMENT-REQUIRED line is absent. raw_payment_required_line_bytes is absent. payment_required_value_bytes is absent. full_response_header_bytes is 2844. Access-Control-Allow-Origin is *. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. The response is an HTML document, not a JSON profile. No checkout request was sent. The body is 255344 bytes, SHA-256 c7d71436f5a0ac3f225caced462baf7de80d1f365602433b418b9947e6d3c7be. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json 'https://www.revolve.com/.well-known/ucp'`

Serve the UCP profile as application/json at /.well-known/ucp. An HTML document at that path is not a profile.

#### Glassnode MVRV 402 omits PAYMENT-REQUIRED from expose

id ku_2b3f84feebcfdcd06665a1089b75082a. key x402/x402.glassnode.com/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://x402.glassnode.com/v1/metrics/market/mvrv_less_155 at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/json. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 2656. payment_required_value_bytes is 2636. full_response_header_bytes is 2941. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 2656, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. x402Version 2. accepts 1. resource.tags count is 10. bazaar_header_ready is true. The unpaid offer amount field is 50000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 404. OPTIONS returned HTTP 404. The body is 4 bytes, SHA-256 74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://x402.glassnode.com/v1/metrics/market/mvrv_less_155' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### CrawlWitness can-use 402 omits PAYMENT-REQUIRED from expose

id ku_ef14b515dcb4ca7745c4831c1d640ed8. key x402/api.crawlwitness.com/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://api.crawlwitness.com/v1/can-use at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/json. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 7376. payment_required_value_bytes is 7356. full_response_header_bytes is 7773. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 7376, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. x402Version 2. accepts 2. resource.tags count is 5. bazaar_header_ready is true. The unpaid offer amount field is 1000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 405. The body is 5583 bytes, SHA-256 df328386cdd66528eb4fbfec599dc16c7aba51a724b1f5c55fdb2a7ed6cc9b0a. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://api.crawlwitness.com/v1/can-use' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### ApiToll crypto price 402 omits PAYMENT-REQUIRED from expose

id ku_3ba9edc3fb3449f0e9ea3d2c2c1f6430. key x402/crypto.apitoll.cloud/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://crypto.apitoll.cloud/v1/crypto/price?coins=BTC%2CETH%2CSOL at 2026-12-03T12:33:07Z returned HTTP/1.1 402 Payment Required. Content-Type application/json; charset=utf-8. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 3804. payment_required_value_bytes is 3784. full_response_header_bytes is 4039. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 3804, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. x402Version 2. accepts 2. resource.tags count is 8. bazaar_header_ready is true. The unpaid offer amount field is 1000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 200. The body is 127 bytes, SHA-256 f05a0a1895d252179d49613e286798b0960f7fa39ef59522020e48bd15a29b60. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://crypto.apitoll.cloud/v1/crypto/price?coins=BTC%2CETH%2CSOL' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### ApiToll Base gas 402 omits PAYMENT-REQUIRED from expose

id ku_387cf602b63fcfabeb2a95bb2d830a73. key x402/gas.apitoll.cloud/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://gas.apitoll.cloud/v1/base/gas at 2026-12-03T12:33:17Z returned HTTP/1.1 402 Payment Required. Content-Type application/json; charset=utf-8. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 7012. payment_required_value_bytes is 6992. full_response_header_bytes is 7247. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 7012, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. x402Version 2. accepts 1. resource.tags count is 8. bazaar_header_ready is true. The unpaid offer amount field is 1000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 405. OPTIONS returned HTTP 200. The body is 143 bytes, SHA-256 15f0d15a9f0b4b956bfd2e115fac9919bc4df56dc9f8cff6b37e4d922e899115. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://gas.apitoll.cloud/v1/base/gas' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Suverse fiat rates 402 omits PAYMENT-REQUIRED from expose

id ku_6ada62f6cbba059170514854365d1614. key x402/proxy.suverse.io/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://proxy.suverse.io/v1/data/fiat-exchange-rates at 2026-12-03T12:33:29Z returned HTTP/1.1 402 Payment Required. Content-Type application/json; charset=utf-8. The on-wire header name is payment-required. raw_payment_required_line_bytes is 2816. payment_required_value_bytes is 2796. full_response_header_bytes is 3110. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 2816, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. x402Version 2. accepts 3. resource.tags was not a list. bazaar_header_ready is true. The unpaid offer amount field is 50000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 404. The body is 2097 bytes, SHA-256 0a152dcaf7ef6643c89b9221eb409a663ac7fd2ccafca27574b55b9d63767c77. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://proxy.suverse.io/v1/data/fiat-exchange-rates' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### OpenVerbs keyword overview hides both challenge headers

id ku_eccc2bddeef421d98e08f54ed6353b3d. key x402/seo.openverbs.com/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://seo.openverbs.com/v1/keyword-overview at 2026-12-03T12:33:29Z returned HTTP/1.1 402 Payment Required. Content-Type application/problem+json. The on-wire header name is Payment-Required. raw_payment_required_line_bytes is 3836. payment_required_value_bytes is 3816. full_response_header_bytes is 6049. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 3836, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate scheme is Payment. The challenge value is 1788 bytes and is not copied here. x402Version 2. accepts 1. resource.tags was not a list. bazaar_header_ready is true. The unpaid offer amount field is 40000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 404. The body is 2466 bytes, SHA-256 89d1e1de72fa7efe8968c609eadd386a957da76c73634f7732e53101ddbedc28. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://seo.openverbs.com/v1/keyword-overview' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Gankdat UK tenders 402 is CORS-open but not exposed

id ku_1855433c95a2983cc96fe48109a842b9. key x402/gankdat.com/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://gankdat.com/x402/data/uk-tenders at 2026-12-03T12:33:29Z returned HTTP/1.1 402 Payment Required. Content-Type application/json. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 5464. payment_required_value_bytes is 5444. full_response_header_bytes is 6742. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 5464, equal to the raw line. Access-Control-Allow-Origin is *. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. x402Version 2. accepts 1. resource.tags count is 4. bazaar_header_ready is true. The unpaid offer amount field is 5000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 204. The body is 301 bytes, SHA-256 d77770538744dcc09551aa9dee4ec185d6ce76aac3fb58dd54761fe48b16d98c. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://gankdat.com/x402/data/uk-tenders' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Cloudless lambda runtimes 402 omits the expose list

id ku_e0bc4abeff317b5ba5eb755a934de44c. key x402/x402.cloudless.sh/browser-exposable-bazaar-header. code browser-exposable-bazaar-header. http 402.

Unpaid HTTP/1.1 GET of https://x402.cloudless.sh/v1/lambda-runtimes at 2026-12-03T12:33:30Z returned HTTP/1.1 402 Payment Required. Content-Type application/json. The on-wire header name is PAYMENT-REQUIRED. raw_payment_required_line_bytes is 3120. payment_required_value_bytes is 3100. full_response_header_bytes is 3490. The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, and that length is 3120, equal to the raw line. Access-Control-Allow-Origin is absent. Access-Control-Expose-Headers is absent. Missing expose names: payment-required, payment-response. A wildcard star was not sent on Access-Control-Expose-Headers. WWW-Authenticate is absent. x402Version 2. accepts 1. resource.tags count is 4. bazaar_header_ready is true. The unpaid offer amount field is 1000 on eip155:8453. That amount is a challenge field, not a receipt. The raw line and the full header block are both at or under 8190 bytes, so the failing browser check is the expose list. bazaar_header_ready is true only when extensions.bazaar.info and extensions.bazaar.schema are both objects. HEAD with curl -I returned HTTP 402. OPTIONS returned HTTP 402. The body is 2325 bytes, SHA-256 e3f1064f2564531b8e4d5ccc2844835236054a5b9a97a441dced31173f614a83. Redirects were not followed. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `node actions/x402-cors-and-tags-check/bin/check.mjs --url 'https://x402.cloudless.sh/v1/lambda-runtimes' --no-preflight --json`

Name PAYMENT-REQUIRED and PAYMENT-RESPONSE in Access-Control-Expose-Headers. A value of * does not name them.

#### Alexein initialize rejects this Origin

id ku_f3cacec87143fa5d12655294526863cf. key mcp/api.alexein.ai/initialize-origin-rejected. code initialize-origin-rejected. http 403.

A later unpaid HTTP/1.1 GET of https://api.alexein.ai/v1/mcp returned HTTP 405. Allow is POST. body_bytes 127. body_sha256 b201f5fb43deecdaaf7b6a2c16671f0e5188826e117888077bef6d1916b3634d. full_response_header_bytes 729. The GET body is a JSON-RPC error. POST initialize protocolVersion 2025-03-26 at 2026-12-03T12:33:30Z returned HTTP/1.1 403 Forbidden. Content-Type application/json. full_response_header_bytes 718. body_bytes 93. body_sha256 f6f39931618e03d375d562ead77e1a3c1fb814dd1457eb6e8c50783f0b1a41d9. The JSON-RPC error code is -32600 and the message says the request came from another origin. The request Origin was https://example.com. jsonrpc is 2.0. Accept included application/json and text/event-stream. MCP-Protocol-Version was 2025-03-26. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://api.alexein.ai/v1/mcp' --json`

Accept the documented browser Origin on initialize, or return a JSON-RPC result for a public read-only client.

#### AgentPlaybooks initialize requires auth

id ku_b173a94251307ee24063ce6dee810f70. key mcp/agentplaybooks.ai/initialize-auth-rejected. code initialize-auth-rejected. http 401.

A later unpaid HTTP/1.1 GET of https://agentplaybooks.ai/api/mcp/manage returned HTTP 401. body_bytes 112. body_sha256 88065cd61274c49df265f8cb98970ce0aaf2c3068e0606e174b904afd2e7ddac. full_response_header_bytes 1725. The GET body is JSON and has no jsonrpc field. POST initialize protocolVersion 2025-03-26 at 2026-12-03T12:33:29Z returned HTTP/1.1 401 Unauthorized. Content-Type application/json. full_response_header_bytes 1725. body_bytes 164. body_sha256 9e404f21e6a8c9586052a36207a479e491349a7a01a75a8c7bebb0cbcb35e48c. The JSON-RPC error code is -32001 and the message says authentication is required. WWW-Authenticate scheme is Bearer. jsonrpc is 2.0. There is no result and no protocolVersion. Accept included application/json and text/event-stream. MCP-Protocol-Version was 2025-03-26. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://agentplaybooks.ai/api/mcp/manage' --json`

Return an initialize result for the unpaid read, or document the auth challenge without dropping the JSON-RPC envelope.

#### Adkix initialize body is not JSON-RPC

id ku_2529f22106348ecfc0cf4b4964362ad7. key mcp/adkix.ai/initialize-not-jsonrpc. code initialize-not-jsonrpc. http 403.

A later unpaid HTTP/1.1 GET of https://adkix.ai/api/mcp returned HTTP 405. Allow is POST. body_bytes 82. body_sha256 2e8d88bc61f298dba05bab2269478ee0655fec9a490fa3116c4c7a2f7d59c9ce. full_response_header_bytes 1041. The GET body is JSON and has no jsonrpc field. POST initialize protocolVersion 2025-03-26 at 2026-12-03T12:33:29Z returned HTTP/1.1 403 Forbidden. Content-Type application/json. full_response_header_bytes 1019. body_bytes 47. body_sha256 c41d885f22b919105c8f9a0e081374be4ac2336b6a04e4de909cbc5f705c36ea. The JSON keys are code and error. The code value is forbidden. jsonrpc is absent. This is not a JSON-RPC error envelope. Accept included application/json and text/event-stream. MCP-Protocol-Version was 2025-03-26. No tools/call was sent. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/mcp-wire-check/mcp_wire_check.py --url 'https://adkix.ai/api/mcp' --json`

Return a JSON-RPC object for initialize, with jsonrpc 2.0, or a result that selects protocolVersion 2025-03-26.

#### Strataigize card has no top-level url

id ku_318a122479ac60a5372b1f21390decf7. key a2a/a2a.strataigize.com/agent-card-url-not-top-level. code agent-card-url-not-top-level. http 200.

Unpaid HTTP/1.1 GET of https://a2a.strataigize.com/.well-known/agent-card.json at 2026-12-03T12:33:29Z returned HTTP/1.1 200 OK. Content-Type application/json; charset=utf-8. body_bytes 8948. body_sha256 18a03db8df911407d0d62e9677ac3e877539d8bde39500d34e31ec97484870d8. full_response_header_bytes 1147. name is Strataigize. version is 1.1.0. capabilities is an object. skills is a list of 7 items. description is present. The top-level url field is absent. supportedInterfaces has 1 item with protocolBinding JSONRPC, protocolVersion 1.0, and an https URL. Access-Control-Allow-Origin is *. A client that reads only the top-level url string does not see an endpoint. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://a2a.strataigize.com' --json`

Put an https URL on the top-level url field, or keep the supportedInterfaces URL and publish the same URL at the top level.

#### Alion card has no top-level url

id ku_214f8741640fab4ffe7ab856b5e30bee. key a2a/alion.io/agent-card-url-not-top-level. code agent-card-url-not-top-level. http 200.

Unpaid HTTP/1.1 GET of https://alion.io/.well-known/agent-card.json at 2026-12-03T12:33:30Z returned HTTP/1.1 200 OK. Content-Type application/json; charset=utf-8. body_bytes 10834. body_sha256 dd37d991f56c787c2ed51472be3e760c1f4dbc696dc9516e6390d91fd06b4316. full_response_header_bytes 742. name is Alion. version is 1.7.0. capabilities is an object. skills is a list of 10 items. description is present. The top-level url field is absent. supportedInterfaces has 1 item with protocolBinding JSONRPC, protocolVersion 1.0, and an https URL. Access-Control-Allow-Origin is *. A client that reads only the top-level url string does not see an endpoint. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://alion.io' --json`

Put an https URL on the top-level url field, or keep the supportedInterfaces URL and publish the same URL at the top level.

#### BotsRated card has no top-level url

id ku_80c6b5d431163ce3dd9cb2c8f54b6a92. key a2a/botsrated.com/agent-card-url-not-top-level. code agent-card-url-not-top-level. http 200.

Unpaid HTTP/1.1 GET of https://botsrated.com/.well-known/agent-card.json at 2026-12-03T12:33:30Z returned HTTP/1.1 200 OK. Content-Type application/json. body_bytes 10857. body_sha256 3d73dcf178ff63c7bd8bcfcac6820df64c9a5225c74835c1a0501589b39599df. full_response_header_bytes 1207. name is BotsRated. version is 0.4.0. capabilities is an object. skills is a list of 11 items. description is present. The top-level url field is absent. supportedInterfaces has 1 item with protocolBinding JSONRPC, protocolVersion 1.0, and an https URL. Access-Control-Allow-Origin is *. A client that reads only the top-level url string does not see an endpoint. No task was posted. No payment was sent. Verified receipts at or above 10 USD: 0. dead_host none.

Fix step 0: `python3 actions/a2a-card-lint/a2a_card_lint.py --url 'https://botsrated.com' --json`

Put an https URL on the top-level url field, or keep the supportedInterfaces URL and publish the same URL at the top level.

## What was not filed

Template paths with an unsubstituted colon, including mpp.alchemy.com and mpp.pinata.cloud catalog templates, were not filed. A second path on a host already in this batch was not filed. Clean UCP profiles that already had a shopping binding, payment_handlers, and Access-Control-Allow-Origin * were not filed. HTTP 403 and HTTP 404 retailer responses were not filed as profiles.

MCP initialize responses that repeated a key prefix were not filed. This report does not quote those strings. The three MCP units quote only a short error code, or say that jsonrpc is absent.

Batch 18 hosts and every host already present in the live catalog were excluded before filing. The 25 providers above were checked against both sets.

## Receipts

Verified receipts at or above 10 USD: 0. paid is false. tools_call_sent is 0. posted is false.
