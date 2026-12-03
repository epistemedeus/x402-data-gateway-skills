# Live Public Agent Protocol Conformance Index

Artifact: 2026-12-03-v5
Probe started: 2026-12-03T12:03:58Z
Probe finished: 2026-12-03T12:08:28Z
Contact: contact@neomorphic.io
Posted: false

This is an offline public projection of a stored unpaid HTTP/1.1 snapshot. Statuses, verdicts, and cohort totals describe that snapshot.
The run used GET and JSON-RPC POST initialize with offered protocolVersion 2025-03-26. Initialization can create server session state. No tools/call, tools/list, or payment was sent.

Requests used `NeomorphicConformanceIndexV5/1.0 (contact@neomorphic.io)` and `X-Pilot-QA: 1`. Research method: x-twitter-agentic-research v1.7.

Six measurement dimensions are recorded: x402, mcp, a2a, storefront, webmcp_detected, and browser_readable_402. browser_exposable_bazaar_header is the bazaar half of that sixth dimension. Both fields are measured on every HTTP 402 row.

browser_readable_402 is true only when Access-Control-Expose-Headers names PAYMENT-REQUIRED and Access-Control-Allow-Origin covers the probe origin (https://example.com or *). A wildcard star in Access-Control-Expose-Headers is false, including when the star sits beside the payment name. This rule treats Access-Control-Allow-Origin * with Access-Control-Allow-Credentials true as inadequate. It is a response-header screen. It excludes OPTIONS, browser execution, and the full CORS checker verdict.

browser_exposable_bazaar_header is true only when the row is HTTP 402, the PAYMENT-REQUIRED header has extensions.bazaar with both an info object and a schema object, and the expose list names PAYMENT-REQUIRED without a wildcard star.

Three payment header sizes are stored when a PAYMENT-REQUIRED line is present: raw_payment_required_line_bytes (the on-wire line including CRLF), payment_required_value_bytes (the bytes after the colon and one space), and full_response_header_bytes (the status line, every header line, and the blank line). The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, which is value bytes plus 20. The raw line uses the same bands as earlier runs: 6500 bytes or fewer PASS, 6501 through 8190 WARN, above 8190 FAIL. A value over 8190 bytes fails. A full header block over 8190 bytes fails. resource.tags over 5 fails. A response with x-vercel-error DEPLOYMENT_DISABLED, or an HTML parked-domain body, is left out.

webmcp_detected keeps three surfaces separate: document.modelContext, navigator.modelContext, and window.toolManager. real_script marks a text match in inline script content or a selected external script. docs_mention marks a match in the remaining markup. docs_mention_only marks a markup match without a script text match. These labels do not establish registration or runtime behavior.

Catalog pagination.total and quality.* are source_claim fields. They are not measured endpoint counts, not receipts, and not revenue. Synthetic QA probes use X-Pilot-QA: 1. They count as agent traffic. They are not customer revenue and they are not outside demand.

## Rates

Targets: 905. PASS 392 (43.3%). WARN 165 (18.2%). FAIL 348 (38.5%).
The captured cohort contains 905 unique input URLs and 902 distinct final URLs. HTTP status observed for 905 records. The cohort includes authentication, payment, and other error statuses.
After removing URL credentials, query strings, and fragments, the public display has 900 distinct input URLs and 897 distinct final URLs. Row IDs preserve input records. final_url_id groups the original final URLs within this snapshot.
The public schema keeps response categories, shape flags, sizes, and digests. It omits remote message and name text, challenge URLs, and free-form catalog descriptions.
Input URLs also present in artifact 2026-12-03-v4: 384.
Input URLs absent from artifact 2026-12-03-v4: 521.
Verified receipts at or above 10 USD: 0.
Posted: false.

| Protocol | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| x402 | 311 | 74 | 3 | 234 | 23.8 | 1.0 | 75.2 |
| mpp | 39 | 12 | 0 | 27 | 30.8 | 0.0 | 69.2 |
| mcp | 203 | 67 | 133 | 3 | 33.0 | 65.5 | 1.5 |
| a2a | 297 | 218 | 6 | 73 | 73.4 | 2.0 | 24.6 |
| ucp | 20 | 20 | 0 | 0 | 100.0 | 0.0 | 0.0 |
| storefront | 35 | 1 | 23 | 11 | 2.9 | 65.7 | 31.4 |

## browser_readable_402

HTTP 402 rows: 303. browser_exposable_bazaar_header: 124. browser_readable_402: 125. Expose names PAYMENT-REQUIRED without a wildcard star: 130. Expose wildcard star: 1.
x402 HTTP 402 rows: 286. bazaar_header_ready: 278 (97.2%).

## MCP initialize

Rows recording POST initialize: 194. tools/call sent: 0. Offered protocolVersion: 2025-03-26.
73 historical records contain a parsed offered-version match. The snapshot lacks the response evidence needed to establish correlated successful initialization.

## webmcp_detected

Pages fetched: 64. Live HTTP 200: 58. real_script: 3. docs_mention: 6. docs_mention_only: 3. none: 52.
Real-script surfaces: document.modelContext 3, navigator.modelContext 1, window.toolManager 0.
Docs-mention surfaces: document.modelContext 6, navigator.modelContext 5, window.toolManager 0.
Layers fetched: inline 33, .mjs 0, chunks 16.

## Source claims

These values are labeled source_claim. They are not the target denominator.
- pagination.total = 93024.
- metadata.count = 100.
- total = 212.
- services = 143.

## QA probes

X-Pilot-QA: 1 is on every request. qa_probes_are_customer_revenue: false. qa_probes_count_as_outside_demand: false. qa_probes_count_as_agent_traffic: true. Verified receipts at or above 10 USD: 0.

## Progression

| Run | Targets | PASS | WARN | FAIL |
| --- | ---: | ---: | ---: | ---: |
| 2026-12-02 | 140 | 22 | 60 | 58 |
| 2026-12-03 | 186 | 32 | 73 | 81 |
| 2026-12-03-v3 | 254 | 50 | 95 | 109 |
| 2026-12-03-v4 | 386 | 117 | 112 | 157 |
| 2026-12-03-v5 | 905 | 392 | 165 | 348 |

## Discovery

- a2a_candidates_added: 147
- a2a_entries_parsed: 212
- bazaar_candidates_added: 180
- bazaar_items_parsed: 420
- bazaar_pages_fetched: 21
- mcp_candidates_added: 96
- mcp_latest_seen: 262
- mcp_registry_pages: 5
- mpp_get_candidates: 65
- mpp_manifest_candidates: 98
- mpp_services_parsed: 143
- ucp_profile_candidates: 29

## Failure modes

| Mode | Count | Example protocol |
| --- | ---: | --- |
| cors_expose_headers_missing | 170 | x402 |
| initialize_rejected | 99 | mcp |
| auth_required | 80 | mcp |
| missing_field | 70 | a2a |
| tags_over_cap | 65 | x402 |
| http_status | 47 | x402 |
| header_block_over_8190 | 46 | x402 |
| billing_absent | 32 | storefront |
| payment_required_line_near_limit | 26 | x402 |
| payment_required_line_over_limit | 26 | x402 |
| payment_required_value_over_limit | 26 | x402 |
| no_envelope | 25 | mcp |
| auth_absent | 22 | storefront |
| initialize_not_jsonrpc | 19 | mcp |
| auth_case_mismatch | 9 | storefront |
| legacy_agent_json_served | 6 | a2a |
| method_not_allowed | 5 | mcp |
| body_incomplete | 3 | mcp |
| initialize_version | 3 | mcp |
| auth_unreachable | 2 | storefront |

## Commercial rows

Folded commercial x402 URLs: 60. Source rows: 60.

Contact: contact@neomorphic.io
