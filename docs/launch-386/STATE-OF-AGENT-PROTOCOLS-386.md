# State of agent protocols, 386-target file

Contact: contact@neomorphic.io

posted=false

external_posts=0

This note applies x-twitter-agentic-research v1.6 to a post-deploy launch. v1.6 keeps two count classes apart. `live_production` is an unpaid read of a public URL, with the clock of that read. `file_on_main` is a file on `main` at `f111f68dd3c5658488242e9ef5b433e8c58e25fd`. A figure keeps the class of the place it was read. This note is the launch package. It is not that commit.

Reading this file sends nothing. The unpaid GETs named below were sent while writing the note, with `X-Pilot-QA: 1` and `User-Agent: Pilot-LaunchDocs/1.0 (contact@neomorphic.io)`. Those probes stay in the record. This note does not move them outside agent traffic, and it does not move them outside customer revenue. The live telemetry summary includes a `qaExcludedCount` field. This note does not subtract that field from agent traffic or from customer revenue. This note states no revenue total.

The handback cards are [TOP-20-HANDBACK-CARDS.md](../../experiments/fix-your-score-v1/TOP-20-HANDBACK-CARDS.md). Draft posts are [the Show HN and X file](SHOW-HN-AND-X-LAUNCH-386.md). The 72 hour procedure is [the checklist](72H-CHANNEL-CHECKLIST.md).

## Sources

| Class | Clock | Where |
| --- | --- | --- |
| file_on_main | `f111f68dd3c5658488242e9ef5b433e8c58e25fd` | [conformance-index/INDEX-2026-12-03-V4.md](../../conformance-index/INDEX-2026-12-03-V4.md) and [index-2026-12-03-v4.json](../../conformance-index/index-2026-12-03-v4.json) |
| file_on_main | same commit | [experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md](../../experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md) |
| file_on_main | same commit | [research/x-cohort-v3/REPORT.md](../../research/x-cohort-v3/REPORT.md) |
| file_on_main | same commit | [distribution/MARKETPLACE-SPLIT-PLAN.md](../../distribution/MARKETPLACE-SPLIT-PLAN.md) |
| live_production | Root-attributed 2026-12-03T09:21Z, unpaid GETs 2026-12-03T09:54Z | The URLs in the next section |

The v4 index file itself uses x-twitter-agentic-research v1.5. v1.6 is the launch rule: separate the two classes, leave drafts at posted=false, and keep QA probes inside the traffic and revenue record.

## live_production

Root-attributed confirmed live at 2026-12-03T09:21Z. The 09:54Z GETs check the same claims. A 09:54Z field that the attribution did not spell out is labeled with that clock.

### WebMCP on 2 of 3 Pilot brands

[https://neomorphic.io/lab/](https://neomorphic.io/lab/) returned HTTP 200 at 2026-12-03T09:54Z. The page source passes `document` into a function that registers tools when `modelContext` is present on that object. The registrations seen in that source are `neomorphic_search_commons` and `neomorphic_lookup_conformance`.

[https://ein.llc/agents/capabilities](https://ein.llc/agents/capabilities) returned HTTP 200 at the same clock. The HTML source does not contain the marker. The page loads `/_astro/capabilities.astro_astro_type_script_index_0_lang.4yJkA6m3.js`, and that script registers tools when `modelContext` is on `document`. One registered name in that script is `ein_assess_formation_route`.

That pair is 2 of 3 Pilot brands with live WebMCP. The third Pilot brand was checked, not assumed. Unpaid GETs of [https://samedaydesk.com/](https://samedaydesk.com/), [https://www.samedaydesk.com/](https://www.samedaydesk.com/), and [https://agents.samedaydesk.com/](https://agents.samedaydesk.com/), plus the homepage script `/assets/index-BIM2WTfK.js`, did not contain `modelContext` or `registerTool`. Gateway #306 below is an x402 header on `agents.samedaydesk.com`. It is not a WebMCP result.

The v4 survey file is a different measurement. It fetched homepage source and did not execute JavaScript. In that file, `https://neomorphic.io/` and `https://ein.llc/` are recorded as neither string. Those homepages are not the `/lab/` and `/agents/capabilities` URLs above.

### 254-target EXP-013 on the web and the API

These reads are the live 254-target EXP-013 surfaces. They are artifact `2026-12-03-v3`. They are not the 386-target v4 file.

| Surface | HTTP | What the 09:54Z body says |
| --- | ---: | --- |
| [https://neomorphic.io/lab/conformance-index/](https://neomorphic.io/lab/conformance-index/) | 200 | Meta description: 254 targets dated 2026-12-03, 50 PASS, 95 WARN, 109 FAIL. |
| [https://neomorphic.io/lab/conformance-index/index.md](https://neomorphic.io/lab/conformance-index/index.md) | 200 | Opening count: 254 targets, 50 PASS, 95 WARN, 109 FAIL. HTTP status observed for 253 targets. x402 fail rate 87.5% (77 of 88). bazaar_header_ready 76 of 82 HTTP 402 responses (92.7%). |
| [https://api.neomorphic.io/api/lab/v1/conformance-index](https://api.neomorphic.io/api/lab/v1/conformance-index) | 200 | `artifact` `2026-12-03-v3`. `generatedAt` `2026-12-03T06:15:59Z`. `totals.measured` 254. `entries` length 254. x402 measured 88, fail 77. |

77 of 88 is 87.5%. That percentage belongs to the live EXP-013 body. The 82.0% figure in the next section belongs to the v4 file. They are different denominators.

### Attestation preview

[https://api.neomorphic.io/api/lab/v1/attestation/preview?host=glim.sh](https://api.neomorphic.io/api/lab/v1/attestation/preview?host=glim.sh) returned HTTP 200 at 2026-12-03T09:54Z. `schema` is `neomorphic.lab.conformance-attestation.v1`. `subjectHost` is `glim.sh`. `verdict` is FAIL. `proof` is `unsigned_snapshot`. `signatureVerified` is false. `onchainVerified` is false. HTTP 200 is the route status. It is not a pass verdict.

### Commons catalog and shards

GET [https://neomorphic.io/commons/units.json](https://neomorphic.io/commons/units.json) at 2026-12-03T09:54Z returned HTTP 200, 1096777 bytes, and a `data` array of 305 records.

Four shards, each HTTP 200 and each body under 100000 bytes (under 100 KB at 1000 bytes per KB):

| Shard | Body bytes |
| --- | ---: |
| [units-x402.json](https://neomorphic.io/commons/units-x402.json) | 96073 |
| [units-mcp.json](https://neomorphic.io/commons/units-mcp.json) | 78126 |
| [units-a2a.json](https://neomorphic.io/commons/units-a2a.json) | 62838 |
| [units-storefront.json](https://neomorphic.io/commons/units-storefront.json) | 34493 |

### Durable telemetry

GET [https://api.neomorphic.io/api/lab/v1/telemetry/summary](https://api.neomorphic.io/api/lab/v1/telemetry/summary) at 2026-12-03T09:54:01Z returned HTTP 200. `generatedAt` is `2026-12-03T09:54:01.709Z`. `coverage.storage` is the exact string `disk-daily-rollup`. `coverage.observedSince` is `2026-12-03T09:21:24.743Z`. `coverage.continuousHistory` is false on this body.

The funnel file on main records `coverage.continuousHistory` as true for its own run, 2026-12-03T08:19:58Z to 2026-12-03T08:20:29Z. That true value stays `file_on_main` at that earlier clock. It is not copied onto the 09:54Z live body.

### Gateway #306

Unpaid GET of the seller-integrity audit on `agents.samedaydesk.com` returned HTTP 402. The decoded `PAYMENT-REQUIRED` value is 4616 bytes. `x402Version` is 2. The accepts array length is 1. `extensions.bazaar` is present, with both an info object and a schema object. Amounts and payee values are omitted.

The prefix `PAYMENT-REQUIRED: ` is 18 bytes. 18 plus 4616 is 4634. Adding CRLF makes the raw line 4636 bytes. The Root-attributed 09:21Z range of 4,634 to 4,636 bytes is those two lengths of the same header. 4636 is inside the 6500 byte pass band used by the index file. This single header is not the v4 `bazaar_header_ready` percentage.

## file_on_main

### Index v4

Artifact `2026-12-03-v4` in [INDEX-2026-12-03-V4.md](../../conformance-index/INDEX-2026-12-03-V4.md). Probe started 2026-12-03T08:46:20Z and finished 2026-12-03T08:46:59Z. Methods were GET, HEAD, and OPTIONS, plus one JSON-RPC `initialize` when a GET returned 405 with Allow containing POST, or 200 with content type `text/event-stream`. The initialize body offered `protocolVersion` `2025-03-26`. No `tools/call` was sent. No payment was sent. User-Agent in that file: `NeomorphicConformanceIndex/1.0 (contact@neomorphic.io)`. Header: `X-Pilot-QA: 1`. Research method on the file: x-twitter-agentic-research v1.5.

Targets: 386. HTTP status observed for 383 targets. PASS 117 (30.3%). WARN 112 (29.0%). FAIL 157 (40.7%).

| Protocol | Targets | PASS | WARN | FAIL | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: |
| x402 | 139 | 24 | 1 | 114 | 82.0 |
| mcp | 117 | 30 | 82 | 5 | 4.3 |
| a2a | 95 | 63 | 6 | 26 | 27.4 |
| storefront | 35 | 0 | 23 | 12 | 34.3 |

114 of 139 x402 targets FAIL. That is 82.0%. Live HTTP 402 x402 endpoints: 133. `bazaar_header_ready` is true for 127 of 133 (95.5%). The check reads `extensions.bazaar` with both an info object and a schema object inside the `PAYMENT-REQUIRED` header. A 402 body does not count. This percentage does not change PASS, WARN, or FAIL.

Header bands in the file: a raw `PAYMENT-REQUIRED` line of 6500 bytes or fewer passes, 6501 through 8190 warns, and above 8190 fails. A value over 8190 fails. A full header block over 8190 fails. `resource.tags` over 5 fails.

POST initialize attempts: 53. Accepted JSON-RPC results: 38. Every accepted result selected `protocolVersion` `2025-03-26`. `tools/call` sent: 0.

Verified receipts at or above 10 USD in that file: 0. A catalog payer count is not a receipt.

### WebMCP in the v4 file

Pages fetched: 100. Live HTTP 200 and not a dead host: 89. `document.modelContext` only: 2. `navigator.modelContext` only: 0. Both strings: 5. Neither string: 82. The check reads fetched page source. It does not execute JavaScript and it does not register a tool.

82 of 89 live pages are absent, meaning neither string. [The cohort report](../../research/x-cohort-v3/REPORT.md) names `https://laso.finance/` as a production agentic site in that set, with both strings in the HTML, and distinguishes it from the spec pages. That is 1 of 89. 1 divided by 89 is 1.1% at one decimal place. The other string hits in the file are the spec, a spec repository, a docs page, an article, and a demo host. They are not counted in the 1.

### Cold-agent funnel v4

[BASELINE-V4-20261203.md](../../experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md) records a run from 2026-12-03T08:19:58Z to 2026-12-03T08:20:29Z. A v4 score is not a rescore of an earlier hop list. Under 15 is the file's own column. Every persona is under 15.

| Persona | v4 friction | Under 15 |
| --- | ---: | --- |
| p1 | 8 | true |
| p2 | 4 | true |
| p3 | 0 | true |
| p4 | 8 | true |
| p5 | 0 | true |
| p6 | 0 | true |
| p7 | 0 | true |
| p8 | 8 | true |
| p9 | 14 | true |
| p10 | 0 | true |

10 of 10 personas are under 15 friction. 5 of 10 are at 0: p3, p5, p6, p7, and p10. The highest v4 score is p9 at 14.

### Nine MIT actions

`main` at `f111f68dd3c5658488242e9ef5b433e8c58e25fd` has nine MIT actions. Each directory below has an MIT license.

| Action | README |
| --- | --- |
| `actions/a2a-card-lint` | [README](../../actions/a2a-card-lint/README.md) |
| `actions/acp-feed-lint` | [README](../../actions/acp-feed-lint/README.md) |
| `actions/agent-storefront-lint` | [README](../../actions/agent-storefront-lint/README.md) |
| `actions/mcp-registry-lint` | [README](../../actions/mcp-registry-lint/README.md) |
| `actions/mcp-wire-check` | [README](../../actions/mcp-wire-check/README.md) |
| `actions/webmcp-lint` | [README](../../actions/webmcp-lint/README.md) |
| `actions/x402-bazaar-check` | [README](../../actions/x402-bazaar-check/README.md) |
| `actions/x402-cors-and-tags-check` | [README](../../actions/x402-cors-and-tags-check/README.md) |
| `actions/x402-wire-watch` | [README](../../actions/x402-wire-watch/README.md) |

`x402-bazaar-check` reads `extensions.bazaar` from the unpaid 402 header and does not settle a payment.

### Three marketplace mirrors awaiting v0.1.0

[MARKETPLACE-SPLIT-PLAN.md](../../distribution/MARKETPLACE-SPLIT-PLAN.md) names three mirror repositories. `publish` in that plan is false. The human release tag in the runbook is `v0.1.0`. This package does not create the repositories, does not create the tag, and does not accept a Marketplace developer agreement.

| Proposed repository | Upstream path |
| --- | --- |
| `epistemedeus/x402-cors-and-tags-check` | `actions/x402-cors-and-tags-check/` |
| `epistemedeus/mcp-wire-check` | `actions/mcp-wire-check/` |
| `epistemedeus/a2a-card-lint` | `actions/a2a-card-lint/` |

## Machine-readable figures

```
count_class live_production pilot_brands_live_webmcp: 2
count_class live_production pilot_brands: 3
count_class live_production exp013_targets: 254
count_class live_production api_measured: 254
count_class live_production api_entries: 254
count_class live_production api_artifact: 2026-12-03-v3
count_class live_production exp013_x402_fail: 77
count_class live_production exp013_x402_targets: 88
count_class live_production exp013_x402_fail_pct: 87.5
count_class live_production attestation_preview_status: 200
count_class live_production attestation_preview_verdict: FAIL
count_class live_production attestation_preview_proof: unsigned_snapshot
count_class live_production commons_units: 305
count_class live_production shard_budget_bytes: 100000
count_class live_production telemetry_storage: disk-daily-rollup
count_class live_production telemetry_continuous_history: false
count_class live_production telemetry_observed_since: 2026-12-03T09:21:24.743Z
count_class live_production gateway_value_bytes: 4616
count_class live_production gateway_prefix_plus_value_bytes: 4634
count_class live_production gateway_line_bytes: 4636
count_class live_production gateway_line_pass_band_max: 6500
count_class file_on_main targets_v4: 386
count_class file_on_main http_status_observed_v4: 383
count_class file_on_main x402_targets: 139
count_class file_on_main x402_fail: 114
count_class file_on_main x402_fail_pct: 82.0
count_class file_on_main bazaar_402: 133
count_class file_on_main bazaar_ready: 127
count_class file_on_main bazaar_pct: 95.5
count_class file_on_main mcp_initialize_attempts: 53
count_class file_on_main mcp_initialize_accepted: 38
count_class file_on_main mcp_initialize_protocol: 2025-03-26
count_class file_on_main webmcp_live_pages: 89
count_class file_on_main webmcp_absent: 82
count_class file_on_main webmcp_production_third_party: 1
count_class file_on_main webmcp_production_third_party_pct: 1.1
count_class file_on_main funnel_v4_personas: 10
count_class file_on_main funnel_v4_under_15: 10
count_class file_on_main mit_actions: 9
count_class file_on_main marketplace_mirrors_awaiting_v0_1_0: 3
posted=false
```

Contact: contact@neomorphic.io
