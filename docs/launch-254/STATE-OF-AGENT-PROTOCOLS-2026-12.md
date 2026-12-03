# State of agent protocols, 2026-12-03

Contact: contact@neomorphic.io

posted=false

This note separates two count classes. It adds no probe of the 254-endpoint set, no revenue figure, and no directory submission.

`live_production` is an unpaid read of a public URL, with the clock of that read. `file_on_main` is a file present on `main` at `eede53366aaac74778debcd6916e22c6db1dab08`. A figure keeps the class of the place it was read. The index file's 254 is `file_on_main`. The House API's `totals.measured` is `live_production`.

Requests for the live reads in this note sent `X-Pilot-QA: 1` and `User-Agent: Pilot-ColdAgentBench/4.0 (contact@neomorphic.io)` or `User-Agent: Pilot-LaunchDocs/1.0 (contact@neomorphic.io)`. Those probes stay in the record. This note does not move them outside agent traffic, and it does not move them outside customer revenue.

Channel drafts and the pre-post commands are in [the channel file](WEBMCP-FIRST-MOVER-AND-CHANNELS.md). The copy-paste checklist is [the AGENTS.md snippet](AGENTS-MD-SNIPPET.md).

## Sources

| Class | Commit on main | Path |
| --- | --- | --- |
| file_on_main | `eede53366aaac74778debcd6916e22c6db1dab08` | [conformance-index/INDEX-2026-12-03-V3.md](../../conformance-index/INDEX-2026-12-03-V3.md) |
| file_on_main | `eede53366aaac74778debcd6916e22c6db1dab08` | [experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md](../../experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md) |
| file_on_main | `eede53366aaac74778debcd6916e22c6db1dab08`, merged in pull request 65 | [research/erc8004-webmcp-v1/WEBMCP-SURVEY-2026-12-03.md](../../research/erc8004-webmcp-v1/WEBMCP-SURVEY-2026-12-03.md) |
| live_production | unpaid reads on 2026-12-03; telemetry `generatedAt` 2026-12-03T08:35:18.297Z; Commons shards at 2026-12-03T08:41:37Z | The URLs in the next section |

Pull request 66 merged the funnel v4 file. Pull request 65 merged the WebMCP survey and `actions/webmcp-lint`.

## live_production

### Commons catalog and four shards

GET `https://neomorphic.io/commons/units.json` at 2026-12-03T08:41:36Z. HTTP 200. Body 1096777 bytes. `data` length 305. SHA-256 `5ae8cbe7b0a2e7bdcf73304e0b9fd652a39eed52ec6d37dc4c4e1eeecb93a098`.

Four compact shards, each HTTP 200 at 2026-12-03T08:41:37Z, each body under 100000 bytes (under 100 KB at 1000 bytes per KB):

| Shard | Body bytes | Records | SHA-256 |
| --- | ---: | ---: | --- |
| [units-x402.json](https://neomorphic.io/commons/units-x402.json) | 96073 | 83 | `378ca89c76c43053f8806167d9f760a0b6f8618cc9c896f19dcc684ddb87a1a0` |
| [units-mcp.json](https://neomorphic.io/commons/units-mcp.json) | 78126 | 56 | `0ad095b71de53d4ed5c2ec5d2dcdf6a73c1983e8ae15d825bf5ee5d68b3e52e6` |
| [units-a2a.json](https://neomorphic.io/commons/units-a2a.json) | 62838 | 46 | `a9ea6387d83c0ef1c31e38fed310b39ad7617c814be0a1febeb424a080a622c1` |
| [units-storefront.json](https://neomorphic.io/commons/units-storefront.json) | 34493 | 24 | `df6873cdab3e4434d2863bc066ee8ac2239c4c1afe42b7f03037f209a85aa7e7` |

The 305 figure is the full `units.json` data array. Each shard count is the data array inside that shard.

### Lab index and House API twin

These two URLs were fetched separately.

| Surface | HTTP | Body bytes | What the body says |
| --- | ---: | ---: | --- |
| [https://neomorphic.io/lab/conformance-index/](https://neomorphic.io/lab/conformance-index/) | 200 | 20870 | Public copy dated 2026-12-03. The visible count on this read is 186. |
| [https://neomorphic.io/lab/conformance-index/index.md](https://neomorphic.io/lab/conformance-index/index.md) | 200 | 4987 | `Measured 186: 32 PASS, 73 WARN, 81 FAIL.` |
| [https://api.neomorphic.io/api/lab/v1/conformance-index](https://api.neomorphic.io/api/lab/v1/conformance-index) | 200 | 24639 | `totals.measured` 186. `entries` length 186. `generatedAt` inside the body is `2026-12-03T03:54:58Z`. SHA-256 `6cf9dfb9b852dd7c8dfe2aed3fb9102a0592926a294fded2fcc801da43274570`. |

Live protocol rows in that API body: x402 60 measured, 6 PASS, 1 WARN, 53 FAIL. MCP 63 measured, 1 PASS, 58 WARN, 4 FAIL. A2A 45 measured, 25 PASS, 6 WARN, 14 FAIL. Storefronts 18 measured, 0 PASS, 8 WARN, 10 FAIL. Totals: 32 PASS, 73 WARN, 81 FAIL.

The host badge `conformance-index/badge.svg?host=agents.samedaydesk.com` returned HTTP 200 `image/svg+xml` with aria-label `agents.samedaydesk.com (storefront): WARN 2026-12-03`. The same route for `ein.llc` returned aria-label `ein.llc (storefront): WARN 2026-12-03`. The generic badge `badge.svg?target=agents.samedaydesk.com&status=pass` returned aria-label `agents.samedaydesk.com: pass 2026-12-03`. That label follows the query. It is a different badge from the host verdict.

The pre-post gate requires the live count to equal 254 before any draft in this folder is posted. On this read the live count is 186, so `posted=false`.

### Telemetry

GET [https://api.neomorphic.io/api/lab/v1/telemetry/summary](https://api.neomorphic.io/api/lab/v1/telemetry/summary). HTTP 200. `generatedAt` `2026-12-03T08:35:18.297Z`. `coverage.storage` is the exact string `disk-daily-rollup`. `coverage.continuousHistory` is true. That string is the durable disk-daily-rollup telemetry.

### Gateway #306 seller header

Unpaid GET of the seller-integrity audit on `agents.samedaydesk.com` returned HTTP 402. `extensions.bazaar` was present, with both an info object and a schema object. `x402Version` was 2. The accepts array length was 1. The header value was 4616 bytes. The raw line `PAYMENT-REQUIRED: ` plus the value plus CRLF was 4636 bytes. 4636 is less than or equal to 6500, so the line is inside the pass band from the index file. Gateway #306 is the name of this live header. Amounts and payee values are omitted here.

### ein.llc/mcp

GET [https://ein.llc/.well-known/mcp.json](https://ein.llc/.well-known/mcp.json) returned HTTP 200. The document sets `transport` to `streamable-http` and its own `protocolVersion` field to `2025-11-25`.

GET [https://ein.llc/mcp](https://ein.llc/mcp) returned HTTP 405 with `Allow: POST`. One unpaid JSON-RPC `initialize`, with `protocolVersion` `2025-03-26`, no payment signature, and no tool call, returned HTTP 200 `application/json`. The result `protocolVersion` was `2025-03-26`. The server name in that result was `io.github.epistemedeus/ein-llc`. The handshake version and the manifest field are different strings. The live endpoint speaks 2025-03-26 on Streamable HTTP.

## file_on_main index v3

Artifact `2026-12-03-v3` in [INDEX-2026-12-03-V3.md](../../conformance-index/INDEX-2026-12-03-V3.md). Probe started 2026-12-03T06:15:59Z and finished 2026-12-03T06:16:23Z. Methods were GET, HEAD, and OPTIONS. No payment was sent. User-Agent in that file: `NeomorphicConformanceIndex/1.0 (contact@neomorphic.io)`. Header: `X-Pilot-QA: 1`.

Targets: 254. HTTP status observed for 253 targets. PASS 50 (19.7%). WARN 95 (37.4%). FAIL 109 (42.9%). Rates use all retained targets, including transport failures without an HTTP status. Dead hosts filtered during that run: 0.

| Run | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-12-02 | 140 | 22 | 60 | 58 | 15.7 | 42.9 | 41.4 |
| 2026-12-03 | 186 | 32 | 73 | 81 | 17.2 | 39.2 | 43.5 |
| 2026-12-03-v3 | 254 | 50 | 95 | 109 | 19.7 | 37.4 | 42.9 |

The 2026-12-03 row (186 targets) matches the shape of the live API body above. The 2026-12-03-v3 row (254 targets) is the later file. The live API body on this writing is the 186-target document.

### v3 protocol rates

| Protocol | Targets | PASS | WARN | FAIL | PASS % | WARN % | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| x402 | 88 | 10 | 1 | 77 | 11.4 | 1.1 | 87.5 |
| mcp | 79 | 1 | 74 | 4 | 1.3 | 93.7 | 5.1 |
| a2a | 61 | 39 | 6 | 16 | 63.9 | 9.8 | 26.2 |
| storefront | 26 | 0 | 14 | 12 | 0.0 | 53.8 | 46.2 |

87.5% of the 88 x402 targets in the v3 file FAIL. 93.7% of the 79 MCP targets WARN. 46.2% of the 26 storefront targets FAIL. A2A FAIL is 16 of 61 (26.2%).

Earlier runs, same four protocols, from the same index file:

| Protocol | 2026-12-02 targets | FAIL % | 2026-12-03 targets | FAIL % | 2026-12-03-v3 targets | FAIL % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| x402 | 42 | 78.6 | 60 | 88.3 | 88 | 87.5 |
| mcp | 48 | 8.3 | 63 | 6.3 | 79 | 5.1 |
| a2a | 32 | 34.4 | 45 | 31.1 | 61 | 26.2 |
| storefront | 18 | 55.6 | 18 | 55.6 | 26 | 46.2 |

MCP WARN was 91.7% on 2026-12-02 (44 of 48), 92.1% on 2026-12-03 (58 of 63), and 93.7% on v3 (74 of 79).

### bazaar_header_ready in the v3 file

Live HTTP 402 x402 endpoints in the file: 82. `extensions.bazaar` with both an info object and a schema object inside the PAYMENT-REQUIRED header: 76 (92.7%). The check reads that header only. A 402 body does not count. This percentage does not change PASS, WARN, or FAIL.

Header bands stored on every challenge in that file: raw on-wire line including CRLF, value bytes after the colon and one space, and the reconstructed line `PAYMENT-REQUIRED: ` plus the value plus CRLF. The raw line and the reconstructed line use the same bands: 6500 bytes or fewer PASS, 6501 through 8190 WARN, above 8190 FAIL. A value over 8190 bytes fails. A full header block over 8190 bytes fails. `resource.tags` over 5 fails.

The 92.7% figure is the v3 file. The 4636 byte line is the single live Gateway #306 header measured above. They are different measurements.

The v3 file cites a Commons catalog of 280 records, SHA-256 `c8c17abd9d015aff8b107594979f24acd70d2a5cf23f6aedded537623162b243`. That citation is inside the index file. The live catalog read above is 305 records and a different SHA-256.

### Failure modes in the v3 file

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

### One unpaid x402 command

Replace `<URL>` with the route you own:

```bash
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json <URL>
```

The v3 file prints this worked example, default method GET:

```bash
curl -fsSL https://neomorphic.io/lab/shims/x402-doctor.py -o x402-doctor.py && python3 x402-doctor.py --json https://402.com.tr/api/x402/base-receipt
```

## Nine MIT actions on main

`main` at `eede53366aaac74778debcd6916e22c6db1dab08` contains nine action directories. Each directory has an MIT license. The v3 index file names eight of them. `webmcp-lint` arrived in pull request 65, after that index file was written, and it is the ninth.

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

`x402-bazaar-check` reads `extensions.bazaar` from the unpaid 402 header and does not settle a payment. The same tree has 31 directories under `skills/`. The v4 file's skills.sh check, pinned to commit `80b8821a9790ac630290249a012b4d0b8bc28296`, records 31 directories, 31 exact names, 8 downloads at HTTP 200, and 23 downloads that were not HTTP 200.

## WebMCP survey, file_on_main, 0/30

[WEBMCP-SURVEY-2026-12-03.md](../../research/erc8004-webmcp-v1/WEBMCP-SURVEY-2026-12-03.md) completed at 2026-12-03T07:12:49Z and is on main through pull request 65. The slice is the first 30 unique `websiteUrl` values from one MCP Registry page. The checker was `webmcp-lint` 0.1.0. A hit counts only in an executable script body.

| Bucket | Pages |
| --- | ---: |
| document.modelContext | 0 |
| navigator.modelContext | 0 |
| absent | 30 |

Executable `registerTool` calls on those 30 pages: 0. Markup mentions on those 30 pages: 0. The survey file calls this the first late-2026 baseline for that slice, and it says the slice is not a census of the agentic web. The call shape the checker uses is `document.modelContext.registerTool` from the Community Group draft. That draft is not a W3C Recommendation.

## Cold-agent funnel v4, file_on_main

[BASELINE-V4-20261203.md](../../experiments/cold-agent-funnel-v4/BASELINE-V4-20261203.md) records a run from 2026-12-03T08:19:58Z to 2026-12-03T08:20:29Z. v4 friction scores the routes in that file. A v4 score is not a rescore of an earlier hop list. Under 15 is the file's own column. Every persona is under 15. Five personas are at 0: p3, p5, p6, p7, and p10.

| Persona | v1 friction | v2 friction | v3 friction | v4 friction | v4 under 15 |
| --- | ---: | ---: | ---: | ---: | --- |
| p1 | 66 | 66 | 16 | 8 | true |
| p2 | 16 | 16 | 12 | 4 | true |
| p3 | 12 | 12 | 0 | 0 | true |
| p4 | 48 | 48 | 8 | 8 | true |
| p5 | 6 | 6 | 8 | 0 | true |
| p6 | 26 | 12 | 6 | 0 | true |
| p7 | none | 0 | 0 | 0 | true |
| p8 | none | 8 | 8 | 8 | true |
| p9 | none | 28 | 14 | 14 | true |
| p10 | none | 0 | 8 | 0 | true |

10 of 10 personas are under 15 friction. 5 of 10 are at 0 friction. The highest v4 score is p9 at 14.

## Remediation

Opt-in contact: contact@neomorphic.io

The doctor shim and the nine action commands are unpaid checks. They do not settle a payment. Public posts stay in [the draft file](SHOW-HN-AND-X-DRAFTS.md) with `posted=false` until the live lab count gate equals 254.

## Machine-readable figures

```
count_class live_production commons_units: 305
count_class live_production shard_count: 4
count_class live_production shard_budget_bytes: 100000
count_class live_production api_measured: 186
count_class live_production api_entries: 186
count_class live_production api_status: 200
count_class live_production static_lab_status: 200
count_class live_production bazaar_line_bytes: 4636
count_class live_production bazaar_value_bytes: 4616
count_class live_production bazaar_line_band_max: 6500
count_class live_production telemetry_storage: disk-daily-rollup
count_class live_production mcp_initialize_protocol: 2025-03-26
count_class live_production mcp_transport: streamable-http
count_class file_on_main targets_v3: 254
count_class file_on_main http_status_observed_v3: 253
count_class file_on_main pass_v3: 50
count_class file_on_main warn_v3: 95
count_class file_on_main fail_v3: 109
count_class file_on_main x402_targets: 88
count_class file_on_main x402_fail: 77
count_class file_on_main x402_fail_pct: 87.5
count_class file_on_main bazaar_402: 82
count_class file_on_main bazaar_ready: 76
count_class file_on_main bazaar_pct: 92.7
count_class file_on_main mit_actions: 9
count_class file_on_main skill_directories: 31
count_class file_on_main webmcp_pages: 30
count_class file_on_main webmcp_executable_document_model_context: 0
count_class file_on_main webmcp_executable_navigator_model_context: 0
count_class file_on_main funnel_v4_personas: 10
count_class file_on_main funnel_v4_under_15: 10
count_class file_on_main funnel_v4_zero_friction: 5
posted=false
```

Contact: contact@neomorphic.io
