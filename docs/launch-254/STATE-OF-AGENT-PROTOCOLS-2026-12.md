# State of agent protocols, 2026-12-03

Contact: contact@neomorphic.io

This report copies figures from two source files. It adds no probe, no revenue figure, and no new measurement.

| Source | Commit | Path |
| --- | --- | --- |
| Live Public Agent Protocol Conformance Index, artifact 2026-12-03-v3 | `6a50a86bed7e06c4ef07ff98d68a2a075200b091` | `conformance-index/INDEX-2026-12-03-V3.md` on `cursor/w17-index-v3-250-plan34-w17-index-v3-250-20261203t0605z-ce7b` |
| Cold-agent funnel baseline v3 | `52eedb8f8717c0ecf6b91557068e232990b586c2` | `experiments/cold-agent-funnel-v3/BASELINE-V3-20261203.md` on `cursor/wave-16-funnel-v3-20261203` |

Main at the base of this branch is `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e`. Those two source commits are not in that main. This file does not edit `conformance-index/` or `experiments/`.

## What each source measured

The index probe started at 2026-12-03T06:15:59Z and finished at 2026-12-03T06:16:23Z. Methods were GET, HEAD, and OPTIONS. No payment was sent and no POST was sent. User-Agent: `NeomorphicConformanceIndex/1.0 (contact@neomorphic.io)`. Header: `X-Pilot-QA: 1`. Research method named by that file: x-twitter-agentic-research v1.4. A URL is live in that file only when the result has an HTTP status from that run. A response with `x-vercel-error: DEPLOYMENT_DISABLED`, or an HTML parked-domain body, is left out of the rates. Dead hosts filtered during that run: 0.

The funnel run started at 2026-12-03T06:00:49Z and finished at 2026-12-03T06:01:22Z. Every probe was GET, HEAD, or OPTIONS with `X-Pilot-QA: 1`. User-Agent: `Pilot-ColdAgentBench/3.0 (contact@neomorphic.io)`. No payment was sent. No POST was sent. No issue was opened. v1 and v2 friction scores are copied from the committed baseline files. A v3 score is not a rescore of the v2 hop list.

## Static Lab and House API

Static Lab status stays on the static URL. The House API status is the live GET of the House API URL. The funnel records `status copied from static: false` on every twin row below. Deploy reference named by the funnel: neomorphic-io PR 572. That run did not fetch that PR.

| Persona | Role | Status | Body bytes | SHA-256 | Fetched at | URL |
| --- | --- | ---: | ---: | --- | --- | --- |
| p1 | static conformance index | 200 | 24518 | `0c502d6030f976008de645189c4a56b94467380c6e8840e15d34195e81a5f51b` | 2026-12-03T06:00:50Z | `https://neomorphic.io/lab/conformance-index/` |
| p1 | static conformance index markdown | 200 | 10664 | `c3cc445c113f010331dcb3cf036d4593148ce3f37fc13131149a61fd6870c94f` | 2026-12-03T06:00:50Z | `https://neomorphic.io/lab/conformance-index/index.md` |
| p1 | House API conformance index | 404 | 444 | `68f3eea628f956f039fb47e26dfbf2aec37cc14e27998b71d96a7754ab4e2ad4` | 2026-12-03T06:00:51Z | `https://api.neomorphic.io/api/lab/v1/conformance-index` |
| p5 | static receipt verifier | 200 | 24793 | `427e92ecb36a75438ad20060e1fc2e4b3b57c50cc2e1e1b63be24adc67452a48` | 2026-12-03T06:00:59Z | `https://neomorphic.io/lab/receipt-verifier/` |
| p5 | House API receipt verifier | 404 | 440 | `12221eef15054e6aec018147ce7abf7f7bc4283aeb653c19b58896a759084539` | 2026-12-03T06:01:00Z | `https://api.neomorphic.io/api/lab/v1/receipt-verifier` |
| p10 | static conformance index | 200 | 24518 | `0c502d6030f976008de645189c4a56b94467380c6e8840e15d34195e81a5f51b` | 2026-12-03T06:01:22Z | `https://neomorphic.io/lab/conformance-index/` |
| p10 | House API conformance index | 404 | 444 | `68f3eea628f956f039fb47e26dfbf2aec37cc14e27998b71d96a7754ab4e2ad4` | 2026-12-03T06:01:22Z | `https://api.neomorphic.io/api/lab/v1/conformance-index` |

The v3 index file contains 254 target results and 253 HTTP statuses. It is not a House API body. The funnel fetched the static lab page about 15 minutes before the v3 probe finished. The static markdown SHA-256 above is the page the funnel saved. It is not a claim that `INDEX-2026-12-03-V3.md` was the body of that GET.

## 140 -> 186 -> 254

The saved runs retained 140, 186, and 254 targets and recorded HTTP status on 139, 185, and 253 targets respectively. Each run retained one MCP transport failure without an HTTP status.

The progression counts targets retained by the dead-host filter, including transport failures without an HTTP status. URLs in `2026-12-03` that are not in the v3 run: 0. URLs in the v3 run that were not in `2026-12-03`: 68.

| Run | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-12-02 | 140 | 22 | 60 | 58 | 15.7 | 42.9 | 41.4 |
| 2026-12-03 | 186 | 32 | 73 | 81 | 17.2 | 39.2 | 43.5 |
| 2026-12-03-v3 | 254 | 50 | 95 | 109 | 19.7 | 37.4 | 42.9 |

## v3 protocol rates

| Protocol | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| x402 | 88 | 10 | 1 | 77 | 11.4 | 1.1 | 87.5 |
| mcp | 79 | 1 | 74 | 4 | 1.3 | 93.7 | 5.1 |
| a2a | 61 | 39 | 6 | 16 | 63.9 | 9.8 | 26.2 |
| storefront | 26 | 0 | 14 | 12 | 0.0 | 53.8 | 46.2 |

87.5% of the 88 live x402 targets FAIL. 93.7% of the 79 live MCP targets WARN. 46.2% of the 26 live storefront targets FAIL. A2A FAIL is 16 of 61 (26.2%).

Earlier runs, same four protocols, from the same index file:

| Protocol | 2026-12-02 targets | FAIL % | 2026-12-03 targets | FAIL % | 2026-12-03-v3 targets | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| x402 | 42 | 78.6 | 60 | 88.3 | 88 | 87.5 |
| mcp | 48 | 8.3 | 63 | 6.3 | 79 | 5.1 |
| a2a | 32 | 34.4 | 45 | 31.1 | 61 | 26.2 |
| storefront | 18 | 55.6 | 18 | 55.6 | 26 | 46.2 |

MCP WARN was 91.7% on 2026-12-02 (44 of 48), 92.1% on 2026-12-03 (58 of 63), and 93.7% on v3 (74 of 79).

## extensions.bazaar

Live HTTP 402 x402 endpoints: 82. `extensions.bazaar` with both an info object and a schema object inside the PAYMENT-REQUIRED header: 76 (92.7%). The check reads that header only. A 402 body does not count. This percentage does not change PASS, WARN, or FAIL. The index name for that flag is `bazaar_header_ready`.

Header bands stored on every challenge: raw on-wire line including CRLF, value bytes after the colon and one space, and the reconstructed line `PAYMENT-REQUIRED: ` plus the value plus CRLF. The raw line and the reconstructed line use the same bands: 6500 bytes or fewer PASS, 6501 through 8190 WARN, above 8190 FAIL. A value over 8190 bytes fails. A full header block over 8190 bytes fails. `resource.tags` over 5 fails.

Sibling card checks on hosts that did not already publish `/.well-known/agent-card.json`: 62. Live cards added from those checks: 1. Not a card: 61.

Commons catalog cited by the index: 280 records. Catalog SHA-256: `c8c17abd9d015aff8b107594979f24acd70d2a5cf23f6aedded537623162b243`. The funnel GET of `https://neomorphic.io/commons/units.json` saved 952611 bytes with that same SHA-256.

## Failure modes in the v3 index

| Mode | Count |
| --- | ---: |
| cors_expose_headers_missing | 57 |
| no_envelope | 47 |
| method_not_allowed | 36 |
| auth_required | 29 |
| header_block_over_8190 | 26 |
| billing_absent | 23 |
| tags_over_cap | 23 |
| registry_flag_missing | 19 |
| payment_required_line_over_limit | 17 |
| payment_required_value_over_limit | 17 |

## One unpaid x402 command

Replace `<URL>` with the route you own:

```bash
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json <URL>
```

The v3 index prints this worked example, default method GET:

```bash
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json https://402.com.tr/api/x402/base-receipt
```

The funnel p1 row for that shim, fetched 2026-12-03T06:00:49Z: HTTP 200, 42859 bytes, SHA-256 `a6dbffc0746e65eb058c7ecf51288c307e83c16bca7f266372c3356730cf1d35`.

## Eight MIT actions

The v3 index names these eight public MIT programs:

| Action | Command shape in the v3 index |
| --- | --- |
| `actions/a2a-card-lint` | `python3 actions/a2a-card-lint/a2a_card_lint.py --url https://10ml.com/.well-known/agent-card.json --json` |
| `actions/acp-feed-lint` | `python3 actions/acp-feed-lint/acp_feed_lint.py --file feed.jsonl --json` |
| `actions/agent-storefront-lint` | `python3 actions/agent-storefront-lint/agent_storefront_lint.py --url https://advisor.trusteed.xyz --json` |
| `actions/mcp-registry-lint` | `python3 actions/mcp-registry-lint/mcp_registry_lint.py --name aero.avioverse/library --json` |
| `actions/mcp-wire-check` | `python3 actions/mcp-wire-check/mcp_wire_check.py --url https://avioverse.aero/mcp --json` |
| `actions/x402-bazaar-check` | `python3 actions/x402-bazaar-check/x402_bazaar_check.py --urls https://apexfaucet.xyz/api/agents/autoregister --json` |
| `actions/x402-cors-and-tags-check` | `node actions/x402-cors-and-tags-check/bin/check.mjs --url https://402.com.tr/api/x402/base-receipt --no-preflight --json` |
| `actions/x402-wire-watch` | `python3 actions/x402-wire-watch/x402_wire_watch.py --urls https://402.com.tr/api/x402/base-receipt --json` |

`x402-bazaar-check` reads `extensions.bazaar` from the unpaid 402 header and does not settle a payment. On main `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e` the tree has the other seven action directories. `actions/x402-bazaar-check/` is not in that tree. The v3 index still names it. This report does not copy that action into main.

## Cold-Agent Funnel v3, our own surfaces

Friction is the funnel's score. Under 15 is the funnel's own column. p1 v3 is 16, so v3 under 15 is false for p1. The other nine personas are under 15 in v3.

| Persona | v1 friction | v2 friction | v3 friction | v2 to v3 | v3 under 15 |
| --- | ---: | ---: | ---: | ---: | --- |
| p1 | 66 | 66 | 16 | -50 | false |
| p2 | 16 | 16 | 12 | -4 | true |
| p3 | 12 | 12 | 0 | -12 | true |
| p4 | 48 | 48 | 8 | -40 | true |
| p5 | 6 | 6 | 8 | +2 | true |
| p6 | 26 | 12 | 6 | -6 | true |
| p7 | none | 0 | 0 | 0 | true |
| p8 | none | 8 | 8 | 0 | true |
| p9 | none | 28 | 14 | -14 | true |
| p10 | none | 0 | 8 | +8 | true |

Dogfooding drops named from v1 to v3: p1 66->16, p3 12->0, p4 48->8, p6 26->6. p6 was already 12 in v2, then 6 in v3. p5 moved 6->8. p10 moved 0->8. Both increases are `api_twin_not_200` on a House API GET 404 while the static twin was HTTP 200.

p1 defects in v3, 16 points: `large_fetch` 4 on `https://api.neomorphic.io/api/v1/knowledge` (128861 bytes, threshold 100000), `api_twin_not_200` 8 on the conformance House API 404, `large_fetch` 4 on `https://neomorphic.io/commons/units.json` (952611 bytes).

p9 used exact token rule v1.3. A row is kept only when `source` is `epistemedeus/x402-data-gateway-skills` and `skillId` equals the query name. Hyphen-separated tokens must be the same sequence. At the recorded funnel pin there were 29 directories. Listed with installs 1: 8. Unseeded action skills: 7. Other: 14. Owner search without `q` returned HTTP 400. Discarded rows: 0. Rows attached: 0. The deterministic seed command recorded there is `npx skills add epistemedeus/x402-data-gateway-skills --all --yes`. That harness does not run it.

Listed with installs 1: `agent-surface-budget-audit`, `company-enrich`, `repo-security-scan`, `schema-generate`, `transaction-receipt`, `wallet-enrich`, `wallet-policy-safety`, `web-extract`.

Unseeded action skills, exact installs absent: `a2a-card-lint`, `acp-feed-lint`, `agent-storefront-lint`, `mcp-registry-lint`, `mcp-wire-check`, `x402-cors-and-tags-check`, `x402-wire-watch`.

## Remediation

Opt-in contact: contact@neomorphic.io

The doctor shim and the eight action commands above are unpaid checks. They do not settle a payment.

## Machine-readable figures

These lines repeat the figures above for an exact check. Values are copied from the two source files.

```
verified_figure targets_2026_12_02: 140
verified_figure targets_2026_12_03: 186
verified_figure targets_v3: 254
verified_figure pass_v3: 50
verified_figure warn_v3: 95
verified_figure fail_v3: 109
verified_figure pass_pct_v3: 19.7
verified_figure warn_pct_v3: 37.4
verified_figure fail_pct_v3: 42.9
verified_figure x402_targets: 88
verified_figure x402_pass: 10
verified_figure x402_warn: 1
verified_figure x402_fail: 77
verified_figure x402_fail_pct: 87.5
verified_figure mcp_targets: 79
verified_figure mcp_pass: 1
verified_figure mcp_warn: 74
verified_figure mcp_fail: 4
verified_figure mcp_warn_pct: 93.7
verified_figure a2a_targets: 61
verified_figure a2a_pass: 39
verified_figure a2a_warn: 6
verified_figure a2a_fail: 16
verified_figure a2a_fail_pct: 26.2
verified_figure storefront_targets: 26
verified_figure storefront_pass: 0
verified_figure storefront_warn: 14
verified_figure storefront_fail: 12
verified_figure storefront_fail_pct: 46.2
verified_figure bazaar_402: 82
verified_figure bazaar_ready: 76
verified_figure bazaar_pct: 92.7
verified_figure p1_v1: 66
verified_figure p1_v2: 66
verified_figure p1_v3: 16
verified_figure p3_v1: 12
verified_figure p3_v2: 12
verified_figure p3_v3: 0
verified_figure p4_v1: 48
verified_figure p4_v2: 48
verified_figure p4_v3: 8
verified_figure p5_v1: 6
verified_figure p5_v2: 6
verified_figure p5_v3: 8
verified_figure p6_v1: 26
verified_figure p6_v2: 12
verified_figure p6_v3: 6
verified_figure p10_v2: 0
verified_figure p10_v3: 8
verified_figure static_conformance_status: 200
verified_figure house_conformance_status: 404
verified_figure static_receipt_status: 200
verified_figure house_receipt_status: 404
verified_figure skills_directories: 29
verified_figure skills_listed_installs_1: 8
verified_figure skills_unseeded_actions: 7
verified_figure skills_other_unlisted: 14
verified_figure catalog_records: 280
```

Contact: contact@neomorphic.io
