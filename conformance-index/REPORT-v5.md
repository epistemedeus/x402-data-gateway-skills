# Live Public Agent Protocol Conformance Index

Artifact: 2026-12-03-v5
Probe started: 2026-12-03T12:03:58Z
Probe finished: 2026-12-03T12:08:28Z
Contact: contact@neomorphic.io
Posted: false

This file records one unpaid read-only HTTP/1.1 run. Methods were GET and one POST initialize when a target was Streamable HTTP. The POST body is JSON-RPC initialize with protocolVersion 2025-03-26. No tools/call was sent. No tools/list was sent. No payment was sent.

Requests used `NeomorphicConformanceIndexV5/1.0 (contact@neomorphic.io)` and `X-Pilot-QA: 1`. Research method: x-twitter-agentic-research v1.7.

Six measurement dimensions are recorded: x402, mcp, a2a, storefront, webmcp_detected, and browser_readable_402. browser_exposable_bazaar_header is the bazaar half of that sixth dimension. Both fields are measured on every HTTP 402 row.

browser_readable_402 is true only when Access-Control-Expose-Headers names PAYMENT-REQUIRED and Access-Control-Allow-Origin covers the probe origin (https://example.com or *). A wildcard star in Access-Control-Expose-Headers is false, including when the star sits beside the payment name. Access-Control-Allow-Origin * with Access-Control-Allow-Credentials true does not cover the origin.

browser_exposable_bazaar_header is true only when the row is HTTP 402, the PAYMENT-REQUIRED header has extensions.bazaar with both an info object and a schema object, and the expose list names PAYMENT-REQUIRED without a wildcard star.

Three payment header sizes are stored when a PAYMENT-REQUIRED line is present: raw_payment_required_line_bytes (the on-wire line including CRLF), payment_required_value_bytes (the bytes after the colon and one space), and full_response_header_bytes (the status line, every header line, and the blank line). The reconstructed line is the 18 byte prefix PAYMENT-REQUIRED: plus the value plus CRLF, which is value bytes plus 20. The raw line uses the same bands as earlier runs: 6500 bytes or fewer PASS, 6501 through 8190 WARN, above 8190 FAIL. A value over 8190 bytes fails. A full header block over 8190 bytes fails. resource.tags over 5 fails. A response with x-vercel-error DEPLOYMENT_DISABLED, or an HTML parked-domain body, is left out.

webmcp_detected keeps three surfaces separate: document.modelContext, navigator.modelContext, and window.toolManager. Discovery has three script layers (inline scripts, same-origin .mjs, and same-origin chunk or asset .js) plus a markup layer. real_script means an executable layer matched. docs_mention means the markup matched. docs_mention_only means the markup matched and no executable layer matched. The check does not register a tool.

Catalog pagination.total and quality.* are source_claim fields. They are not measured endpoint counts, not receipts, and not revenue. Synthetic QA probes use X-Pilot-QA: 1. They count as agent traffic. They are not customer revenue and they are not outside demand.

## Rates

Targets: 905. PASS 392 (43.3%). WARN 165 (18.2%). FAIL 348 (38.5%).
HTTP status observed for 905 targets. Unique live verified endpoints: 905.
Retained from artifact 2026-12-03-v4 and still live on this run: 384.
New unique live endpoints added beyond artifact 2026-12-03-v4: 521.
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

POST initialize attempts: 194. Accepted JSON-RPC results: 73. tools/call sent: 0. Offered protocolVersion: 2025-03-26.

## webmcp_detected

Pages fetched: 64. Live HTTP 200: 58. real_script: 3. docs_mention: 6. docs_mention_only: 3. none: 52.
Real-script surfaces: document.modelContext 3, navigator.modelContext 1, window.toolManager 0.
Docs-mention surfaces: document.modelContext 6, navigator.modelContext 5, window.toolManager 0.
Layers fetched: inline 33, .mjs 0, chunks 16.

## Source claims

These values are labeled source_claim. They are not the target denominator.
- cdp_bazaar_pagination_total: pagination.total = 93024. Publisher catalog size. It is not the measured endpoint count.
- mcp_registry_page_count: metadata.count = 100. Count of rows in one registry page. It is not the number of live endpoints measured here.
- a2a_registry_total: total = 212. Registry total. Only card URLs that answer HTTP on this run are measured endpoints.
- mpp_catalog: services = 143. The catalog document lists services. payment.amount inside it is a source claim, not a receipt and not a probe count.
- quality_fields: quality.l30DaysTotalCalls, quality.l30DaysUniquePayers, quality.lastCalledAt = None. Bazaar quality.* values were not copied onto rows and were not used as receipts, revenue, or the target count.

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

| Mode | Count | Example |
| --- | ---: | --- |
| cors_expose_headers_missing | 170 | https://402.com.tr/api/x402/base-receipt |
| initialize_rejected | 99 | https://13f.ai/api/mcp |
| auth_required | 80 | https://a1lane.ai/mcp/v1 |
| missing_field | 70 | https://10ml.com/.well-known/agent-card.json |
| tags_over_cap | 65 | https://402.com.tr/api/x402/base-receipt |
| http_status | 47 | https://767-2676.com/v1/receipt |
| header_block_over_8190 | 46 | https://agent402.tools/api/tx-receipt |
| billing_absent | 32 | https://0x4149.app |
| payment_required_line_near_limit | 26 | https://agents.dyoeway.org/verify |
| payment_required_line_over_limit | 26 | https://agent402.tools/api/tx-receipt |
| payment_required_value_over_limit | 26 | https://agent402.tools/api/tx-receipt |
| no_envelope | 25 | https://actwise.ai/ideation/mcp/v1 |
| auth_absent | 22 | https://0x4149.app |
| initialize_not_jsonrpc | 19 | https://actwise.ai/ideation/mcp/v1 |
| auth_case_mismatch | 9 | https://advisor.trusteed.xyz |
| legacy_agent_json_served | 6 | https://agent402.tools/.well-known/agent.json |
| method_not_allowed | 5 | https://agentxray.ai/api/mcp |
| body_incomplete | 3 | https://agenticfabricationnetwork.ai/mcp |
| initialize_version | 3 | https://a2uicatalog.ai/mcp-docs |
| auth_unreachable | 2 | https://agentosaurus.com |

## Commercial rows

Folded commercial x402 URLs: 60. Source rows: 60.

Contact: contact@neomorphic.io
