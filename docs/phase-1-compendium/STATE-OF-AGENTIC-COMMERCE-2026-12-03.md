# State of agentic commerce, 2026-12-03

posted: false

Contact: contact@neomorphic.io

This note is the Phase 1 compendium for the 3-layer agent commerce stack. It records unpaid reads. The batch clock for the live GETs is 2026-12-03T12:33:44Z. User-Agent: `Phase1Compendium/1.0 (contact@neomorphic.io)`. Header: `X-Pilot-QA: 1`.

`qa_probes_are_customer_revenue` is false. `qa_probes_count_as_outside_demand` is false. `qa_probes_count_as_agent_traffic` is true. Synthetic QA probes stay inside agent traffic. Verified receipts at or above 10 USD: 0.

The machine-readable index is [COMPENDIUM-INDEX.json](COMPENDIUM-INDEX.json). A figure below keeps the lane of the bytes it came from.

## Three populations

Open pull request 77 holds the v5 file: 905 targets, 392 PASS, 165 WARN, 348 FAIL.

Live production API entries: 386. Live HTTP status observed: 383.

Live Commons catalog records: 330.

905, 386, and 330 are three different populations. 383 is the count of v4 rows that returned an HTTP status, inside the 386-entry artifact. It is the same population as the live API, with three rows that have a target record and no observed status in that artifact's own `http_status_observed` field.

| Lane | Artifact | What was measured | SHA-256 of the bytes read |
| --- | --- | --- | --- |
| open pull request 77 | 2026-12-03-v5 | 905 targets, 392 PASS, 165 WARN, 348 FAIL | `fc7781c802598a53a94d7b72699efed74aaf995791d03cf0619ac81ced2204f2` |
| live_production API and lab markdown | 2026-12-03-v4 | 386 entries, 117 PASS, 112 WARN, 157 FAIL, live HTTP 383 | API `427ba79595a98b4c1e6d778906a242cf7cb8a0293744e8b4d0a892d00375b297` |
| file_on_main `ce59cf8b0235ae13b1e42724c537fd7dec24f0a4` | 2026-12-03-v4 | 386 results, same 117 / 112 / 157 split, HTTP status observed 383 | `8d7ce318dbc60d46132df5806f43fc21838548388afa8e2dcd865a455a5331c6` |
| live_production Commons | units.json | 330 records | `62d7e8d1b6faaee98714bc387ed49961b6fc20995be249841abc8f586d3e9af3` |

Two GETs of the v5 raw URL, at 2026-12-03T12:26:32Z and 2026-12-03T12:33:44Z, both returned 3064476 bytes and the SHA-256 above. The Git blob SHA-1 of that path on the pull request head is `c9a31319c2b7b5da2df8b956d2de60eefed6a6b6`. The raw response etag was `f84051f6e6e2283c7fa820feefa6299dbdc6458a45b5ee6dd36466da62ec9823`. That etag is a different identifier from the body SHA-256.

A public GitHub search of `org:epistemedeus type:pr 578` returned 0. This note attaches no file and no target count to pull request 578.

## live_production

GET [https://api.neomorphic.io/api/lab/v1/conformance-index](https://api.neomorphic.io/api/lab/v1/conformance-index) returned HTTP 200, 28254 bytes. `artifact` is `2026-12-03-v4`. `generatedAt` is `2026-12-03T08:46:20Z`. `totals.measured` is 386. `entries` length is 386. `liveHttp` is 383. `httpStatusObserved` is 383. The body has no `mpp` key and no `ucp` key under `byProtocol`.

| Protocol | Measured | PASS | WARN | FAIL |
| --- | ---: | ---: | ---: | ---: |
| x402 | 139 | 24 | 1 | 114 |
| MCP | 117 | 30 | 82 | 5 |
| A2A | 95 | 63 | 6 | 26 |
| Agentic storefronts | 35 | 0 | 23 | 12 |

114 of 139 x402 rows fail. The API field `x402FailPercent` is 82. `bazaarHeaderReady` is 127 of 133 HTTP 402 x402 rows, 95.5%. MCP initialize accepted 38 results at protocolVersion `2025-03-26`. `toolsCallSent` is 0. `paid` is false.

WebMCP on this live body: 100 pages fetched, 89 live HTTP 200, 2 canonical `document.modelContext`, 0 deprecated `navigator.modelContext` only, 5 both, 82 absent. 82 of 89 is 92.1%.

GET [https://neomorphic.io/lab/conformance-index/index.md](https://neomorphic.io/lab/conformance-index/index.md) returned HTTP 200, 23593 bytes, SHA-256 `949d9c53131b621365d59650ba7babaa2b7f41e821f49bb9358e009d6c7126ff`. The opening lines say artifact 2026-12-03-v4, 386 targets, 117 PASS, 112 WARN, 157 FAIL, live HTTP 383. The progression line on that page is 140, then 186, then 254, then 386. The string EXP-013 is absent from that markdown.

GET [https://neomorphic.io/commons/units.json](https://neomorphic.io/commons/units.json) returned HTTP 200, 1198203 bytes, and a `data` array of 330 records. SHA-256 `62d7e8d1b6faaee98714bc387ed49961b6fc20995be249841abc8f586d3e9af3`. The v5 file's `units_catalog`, fetched at 2026-12-03T12:06:22Z, records the same byte length, the same SHA-256, and 330 records.

## file_on_main

`main` at `ce59cf8b0235ae13b1e42724c537fd7dec24f0a4` holds [conformance-index/index-2026-12-03-v4.json](https://github.com/epistemedeus/x402-data-gateway-skills/blob/ce59cf8b0235ae13b1e42724c537fd7dec24f0a4/conformance-index/index-2026-12-03-v4.json). 1184329 bytes. SHA-256 `8d7ce318dbc60d46132df5806f43fc21838548388afa8e2dcd865a455a5331c6`. `results` length 386. The counts object matches the live API split above, including bazaar 127 of 133 and the WebMCP summary 100 / 89 / 2 / 0 / 5 / 82. Research method on that file: x-twitter-agentic-research v1.5. Probe window: 2026-12-03T08:46:20Z to 2026-12-03T08:46:59Z.

POST initialize in that file: attempted 53, accepted 38, every accepted result selected `2025-03-26`, `tools_call_sent` 0, `paid` false.

The file's `units_catalog` is a snapshot, not the live catalog. It records 305 records, 1096777 bytes, SHA-256 `5ae8cbe7b0a2e7bdcf73304e0b9fd652a39eed52ec6d37dc4c4e1eeecb93a098`, fetched at 2026-12-03T08:53:15Z.

The same commit has 9 MIT action directories and 31 `skills/*/SKILL.md` files. The nine LICENSE files are byte-identical. SHA-256 `c9e2795d29bf1008cbd36ac045bd3c77d537438a51d8dda34e158f4e82a6a27c`. A 10th action directory is absent from that tree. The starting claim of 10 MIT actions does not match this commit. The measured directory count is 9.

## Open pull request 77

Pull request 77 is open. Head `cursor/w26-index-v5-460-plan34-w26-index-v5-460-20261203t1135z-2884`. Base `main`. The v5 index is not on `main`.

Raw URL: [index-2026-12-03-v5.json](https://raw.githubusercontent.com/epistemedeus/x402-data-gateway-skills/cursor/w26-index-v5-460-plan34-w26-index-v5-460-20261203t1135z-2884/conformance-index/index-2026-12-03-v5.json).

The file's own probe block uses x-twitter-agentic-research v1.7, User-Agent `NeomorphicConformanceIndexV5/1.0 (contact@neomorphic.io)`, and `X-Pilot-QA: 1`. Window: 2026-12-03T12:03:58Z to 2026-12-03T12:08:28Z. Methods were GET and one JSON-RPC `initialize` with `protocolVersion` `2025-03-26`. `tools/call` sent: 0. `tools/list` sent: 0. Payment header sent: 0. `posted` is false. Verified receipts at or above 10 USD: 0.

`counts.targets` is 905. A recount of `results` is 905. Verdict recount: 392 PASS, 165 WARN, 348 FAIL. HTTP status was observed for all 905 rows.

| Protocol | Targets | PASS | WARN | FAIL | FAIL share |
| --- | ---: | ---: | ---: | ---: | ---: |
| x402 | 311 | 74 | 3 | 234 | 234 of 311 is 75.2% |
| mpp | 39 | 12 | 0 | 27 | 27 of 39 is 69.2% |
| mcp | 203 | 67 | 133 | 3 | 3 of 203 is 1.5% |
| a2a | 297 | 218 | 6 | 73 | 73 of 297 is 24.6% |
| ucp | 20 | 20 | 0 | 0 | 0 of 20 is 0.0% |
| storefront | 35 | 1 | 23 | 11 | 11 of 35 is 31.4% |

The header field `inherited_targets` is 384 and `new_live_targets` is 521. 384 plus 521 is 905. The row field `retained_from_v4` is true on 383 rows and false on 522 rows. 383 plus 522 is 905. `prior_targets` is 383. Rows whose `source` is `index-2026-12-03-v4` number 381. This note keeps those integers side by side. The verdict totals do not depend on which inherited split a reader uses.

Catalog `pagination.total` 93024, one MCP registry page count of 100, an A2A registry total of 212, and 143 MPP catalog services are `source_claim` fields in the file. They are publisher or registry sizes. They are not the 905.

## Layer 1. Discovery and browser tools

Layer 1 is how an agent finds a business surface before it calls a tool or reads a payment challenge. On the v5 file that surface is UCP plus a WebMCP survey. On the live sites it is the three Pilot registrations below. The live API artifact has neither a UCP block nor the v5 WebMCP survey.

### UCP

The v5 file keeps a row when `GET /.well-known/ucp` returns HTTP 200 JSON with a `ucp` member. 20 candidates were measured. 20 returned HTTP 200. 20 are PASS. 0 are WARN. 0 are FAIL. Source on every row: `ucp-well-known`. That 20/20 result lives on pull request 77.

### WebMCP, from the bytes fetched this run

The imperative registration in the Community Group source is `document.modelContext.registerTool`. The Bikeshed source at [index.bs](https://raw.githubusercontent.com/webmachinelearning/webmcp/main/index.bs) returned HTTP 200, 110959 bytes, SHA-256 `08d7a09ce2e4b04a9cb8243fdcaf21bcd50c7d8da0575e7394642de67661a1e3`. Counts in that file: `document.modelContext` 17, `registerTool` 18, `readOnlyHint` 5, `consequentialHint` 6, `untrustedContentHint` 6, `navigator.modelContext` 0, `window.toolManager` 0, `toolname` 0, `tooldescription` 0.

The rendered report at [webmachinelearning.github.io/webmcp](https://webmachinelearning.github.io/webmcp/) returned HTTP 200, 600190 bytes, SHA-256 `5552b0f40c4ea4e353639eda71516510661858a3bfc09429f39278f7d54b77c9`. That HTML contains 0 `<form` tags. The `toolname` hits in it are IDL `toolName` members on tool events, not an HTML form attribute named `toolname`. This run did not find a declarative `<form toolname tooldescription>` surface in those two documents.

Chrome's update note at [developer.chrome.com/docs/ai/webmcp/updates](https://developer.chrome.com/docs/ai/webmcp/updates) returned HTTP 200, 206815 bytes, SHA-256 `abe4ddb2c1ff8bb48d338cb02b5b999756ddb01ec05704261dc4d5e4ad818d3a`. The page heading is "Remove navigator.modelContext". The sentence says `navigator.modelContext`, deprecated in Chrome 150, is removed as of Chrome 152.0.7943.0, and tells the reader to use `document.modelContext`. `window.toolManager` occurs 0 times on that page. The same page shows `untrustedContentHint` inside an annotations example.

On `main`, `skills/webmcp-lint/SKILL.md` names three checker surfaces: canonical `document.modelContext.registerTool`, removed `navigator.modelContext`, and emerging `window.toolManager` behind the experimental WebMCPv2 flag (Chromium CL 8806158, as that skill cites it). The v5 survey and the cohort v4 report both measured `window.toolManager` at 0 in fetched production scripts. The checker still names the surface. A zero count and a named checker surface are both in the record.

### Three Pilot brands, live this run

Each brand returned HTTP 200 on the surface that actually registers tools. The registrations guard on a `modelContext` property and call `registerTool`. The contiguous string `document.modelContext` is 0 in all three of these bodies, because the code uses a parameter or `document` and then reads `.modelContext`.

| Brand | Surface this run read | Tools registered in that source |
| --- | --- | --- |
| Neomorphic Lab | [https://neomorphic.io/lab/](https://neomorphic.io/lab/) inline script, 25881 bytes, SHA-256 `53c16ab7cfc16187e2c019051bf1e647d5444fed3b4f85e522146a8e006489a2` | `neomorphic_search_commons`, `neomorphic_lookup_conformance` |
| EIN.LLC | [capabilities script](https://ein.llc/_astro/capabilities.astro_astro_type_script_index_0_lang.4yJkA6m3.js), 18217 bytes, SHA-256 `637bf4976230079f2f99e289477feeab9689bf060787a3d722377ab1b0602dd1` | `ein_assess_formation_route`, `ein_get_compliance_checklist` |
| SameDayDesk | [samedaydesk.mjs](https://samedaydesk.com/webmcp/samedaydesk.mjs), 2674 bytes, SHA-256 `aa3ec65c9658f1fefd54a740b24c298a7983ad9b8243996313992d107f290e41` | `samedaydesk_check_seller_audit_requirements`, `samedaydesk_get_agent_discovery_routes` |

The Lab inline script sets `readOnlyHint` true, `consequentialHint` false, and `untrustedContentHint` true, and it passes an `AbortSignal`. The EIN.LLC script contains `readOnlyHint` and `consequentialHint`. `untrustedContentHint` occurs 0 times in that script. The SameDayDesk module exports `registerSameDayDeskWebMcp`, registers both tools with `readOnlyHint` true and `consequentialHint` false, and calls that export when `document` has `modelContext`.

[https://samedaydesk.com/for-agents](https://samedaydesk.com/for-agents) returned HTTP 200, 42779 bytes, and contains the `samedaydesk.mjs` path once. `registerTool` occurs 0 times in that HTML. The homepage bundle `index-BIM2WTfK.js` also has `registerTool` 0 and `modelContext` 0. The SameDayDesk registration measured here is the module, not the homepage bundle.

### v5 WebMCP survey, a different set

The v5 survey fetched 64 pages. Live HTTP 200: 58. `real_script`: 3. `docs_mention`: 6. `docs_mention_only`: 3. `none`: 52. Real-script surfaces: `document.modelContext` 3, `navigator.modelContext` 1, `window.toolManager` 0.

The three `real_script` pages are the WebMCP GitHub repository page, laso.finance, and a richdevtools origin-trial article. Those three URLs are not the Lab page, the EIN.LLC capabilities script, or `samedaydesk.mjs`. The survey's 3 real scripts and the 3 Pilot brands are different sets. Both counts are real. They answer different questions.

## Layer 2. Capabilities and skills

Layer 2 is how an agent reaches a capability once it has a host: MCP initialize, an agent card, a registry row, or a skills.sh skill. The v5 MCP and A2A blocks are on pull request 77. The registry rows and the skills.sh responses below are live GETs from this run. The 31 skill directories are file_on_main.

### MCP

v5 measured 203 MCP targets: 67 PASS, 133 WARN, 3 FAIL. POST `initialize` attempts: 194. Accepted JSON-RPC results: 73. Every accepted result selected `protocolVersion` `2025-03-26`. `tools/call` sent: 0. `paid` is false. The offered version string in the probe is `2025-03-26`.

The live API, still on the v4 artifact, records 38 accepted initializes at the same protocol version and 0 `tools/call`. 38 and 73 are successive measurements, not one denominator.

### Official MCP Registry

Three search reads returned HTTP 200. Each name has an official `active` row with `isLatest` true.

| Name | Latest version this run read | publishedAt | Search metadata.count |
| --- | --- | --- | ---: |
| `io.github.epistemedeus/neomorphic-commons` | 1.0.0 | 2026-12-03T10:41:42.619366Z | 1 |
| `com.samedaydesk/task-evidence` | 1.2.0 | 2026-10-10T11:03:41.415815Z | 1 |
| `io.github.epistemedeus/ein-llc` | 2026.11.24 | 2026-11-24T18:35:01.791824Z | 3 |

The EIN.LLC search also returned active versions 2026.09.24 and 2026.11.23 with `isLatest` false. The title on the latest row is `EIN.LLC: Form a US company`. The SameDayDesk title is `SameDayDesk agent tools`.

Search URLs:

- [neomorphic-commons](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.epistemedeus/neomorphic-commons)
- [task-evidence](https://registry.modelcontextprotocol.io/v0.1/servers?search=com.samedaydesk/task-evidence)
- [ein-llc](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.epistemedeus/ein-llc)

### A2A

v5 measured 297 agent-card targets: 218 PASS, 6 WARN, 73 FAIL. 73 of 297 is 24.6%. The live v4 artifact measured a smaller set: 95 targets, 63 PASS, 6 WARN, 26 FAIL.

### Skills and the nine action skills

`main` has 31 skill directories. 15 of those `SKILL.md` files declare `license: MIT` in frontmatter. The other 16 have a name and description and do not carry that frontmatter line.

skills.sh download checks at 2026-12-03T12:33:44Z, one GET per directory name:

- HTTP 200: 17 skills.
- HTTP 404: 14 skills. Each 404 body is 21 bytes with SHA-256 `d2dfdc9511fbeaa0701d1f8730f4989313b062ca1b61a2bd8bed8f4f5d654b5d`.

The 9 action skills all returned HTTP 200. That is 9 of 9.

| Action skill | HTTP | Bytes |
| --- | ---: | ---: |
| a2a-card-lint | 200 | 3564 |
| acp-feed-lint | 200 | 3126 |
| agent-storefront-lint | 200 | 3812 |
| mcp-registry-lint | 200 | 3383 |
| mcp-wire-check | 200 | 3639 |
| webmcp-lint | 200 | 6568 |
| x402-bazaar-check | 200 | 3784 |
| x402-cors-and-tags-check | 200 | 3930 |
| x402-wire-watch | 200 | 4018 |

The directory page [skills.sh/epistemedeus/x402-data-gateway-skills](https://skills.sh/epistemedeus/x402-data-gateway-skills) returned HTTP 200, 69992 bytes, SHA-256 `ca3d15c349e71593d1630f42f88c6f58347698269157570fc427050de7bffc33`. Visible text says 17 skills and 17 total installs. It lists the same 17 names that returned download HTTP 200, and it shows installs 1 on each row. This note does not convert that display count into a receipt. Verified receipts at or above 10 USD stay 0.

Search index status, same clock, is a separate fact from the download API and from the directory page:

- `q=webmcp-lint` returned HTTP 200 and `count` 0.
- `q=x402-cors` returned HTTP 200 and `count` 0.
- `q=a2a-card` returned HTTP 200 and `count` 0.
- `q=company-enrich` returned HTTP 200 and `count` 1, id `epistemedeus/x402-data-gateway-skills/company-enrich`, installs 1.
- `owner=epistemedeus` with no query returned HTTP 400 and `Query must be at least 2 characters`.

`webmcp-lint` is on the directory page and returns download HTTP 200, and the Algolia query for that exact name returned count 0. Download success and search-index presence are different checks.

### Nine actions, four Marketplace repositories

The nine action directories on `main` are `a2a-card-lint`, `acp-feed-lint`, `agent-storefront-lint`, `mcp-registry-lint`, `mcp-wire-check`, `webmcp-lint`, `x402-bazaar-check`, `x402-cors-and-tags-check`, and `x402-wire-watch`. Eight `action.yml` files set `author` to SameDayDesk. `x402-cors-and-tags-check` sets `author` to `neomorphic`.

Four of those actions also exist as public MIT repositories with a GitHub release and an HTTP 200 Marketplace page whose title matches the action and whose HTML contains `epistemedeus`:

| Repository | releases/latest | Marketplace page |
| --- | --- | --- |
| [epistemedeus/x402-cors-and-tags-check](https://github.com/epistemedeus/x402-cors-and-tags-check) | v0.2.0 at 2026-12-03T12:26:10Z | [x402 CORS and tags check](https://github.com/marketplace/actions/x402-cors-and-tags-check) |
| [epistemedeus/a2a-card-lint](https://github.com/epistemedeus/a2a-card-lint) | v0.1.0 at 2026-12-03T10:28:51Z | [A2A card lint](https://github.com/marketplace/actions/a2a-card-lint) |
| [epistemedeus/mcp-wire-check](https://github.com/epistemedeus/mcp-wire-check) | v0.1.0 at 2026-12-03T10:28:48Z | [MCP wire check](https://github.com/marketplace/actions/mcp-wire-check) |
| [epistemedeus/webmcp-lint](https://github.com/epistemedeus/webmcp-lint) | v0.2.0 at 2026-12-03T12:25:43Z | [WebMCP lint](https://github.com/marketplace/actions/webmcp-lint) |

The A2A Marketplace HTML also contains the string `v0.3.0`. The releases/latest tag from the GitHub API is `v0.1.0`. This note uses the API tag as the latest release and does not promote every version string in the HTML.

## Layer 3. Payment and settlement

Layer 3 is the unpaid challenge an agent can read before any payment. v5 separates x402 `PAYMENT-REQUIRED` from MPP `WWW-Authenticate`. The commercial silent-fail fraction is a third score, recomputed from v5 rows, and it is not the x402 FAIL percentage.

### x402 on the v5 file

311 x402 targets: 74 PASS, 3 WARN, 234 FAIL. 234 of 311 is 75.2%. HTTP status 402 on x402 rows: 286. `bazaar_header_ready` is true for 278 of those 286. 278 of 286 is 97.2%. The check reads `extensions.bazaar` with both an info object and a schema object inside the `PAYMENT-REQUIRED` header.

Across every protocol, HTTP 402 rows number 303 (286 x402 and 17 mpp). `browser_readable_402` is true for 125 of 303. 125 of 303 is 41.3%. `browser_exposable_bazaar_header` is true for 124 of 303. The file's definition says `browser_readable_402` is true only when `Access-Control-Expose-Headers` names `PAYMENT-REQUIRED` and `Access-Control-Allow-Origin` covers `https://example.com` or `*`, and a wildcard star in the expose list is false.

On the live v4 artifact the x402 denominator is 139, the fail count is 114, and bazaar readiness is 127 of 133 (95.5%). 75.2% and 82% answer different denominators. The live page still prints 82.0% (114 of 139).

### Commercial rows folded into v5

The v5 file marks 60 x402 rows `commercial_cors` true. This compendium did not send a new probe to those 60 hosts. It recounted the stored fields.

All 60 are HTTP 402. All 60 are `bazaar_header_ready`. 42 have `exposes_payment_required` false. 18 have it true. 16 have `browser_readable_402` true. Conformance verdicts on the same 60 rows are 46 FAIL and 14 PASS. 42 and 46 are different scores: silent expose failure versus the full verdict.

42 of 60 is 70.0%. The file_on_main audit `experiments/commercial-cors-audit-v1/results-2026-12-03.json` records the same 42, the same 18 expose passes, and the same 16 browser-readable rows, from its own run at 2026-12-03T10:44:45Z to 2026-12-03T10:44:55Z.

8 of 8 rows whose hosts are Massive, Apify, Bitrefill, CoinGecko, or Brave Search have `exposes_payment_required` false. The SameDayDesk seller-integrity row is PASS, HTTP 402, `bazaar_header_ready` true, `exposes_payment_required` true, and `browser_readable_402` true:

[https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com&requireBazaar=true&requiredPaths=decision%2Coffers&route=%2Fcommerce%2Fpayment-offer-preflight](https://agents.samedaydesk.com/commerce/seller-integrity-audit?method=GET&origin=https%3A%2F%2Fagents.samedaydesk.com&requireBazaar=true&requiredPaths=decision%2Coffers&route=%2Fcommerce%2Fpayment-offer-preflight)

That URL is an x402 challenge measurement. It is a different surface from the WebMCP module in Layer 1.

### MPP

v5 measured 39 MPP targets: 12 PASS, 0 WARN, 27 FAIL. 27 of 39 is 69.2%. HTTP 402: 17. `www_authenticate_present` is true on those 17 and false on the other 22. The index stores the boolean. It does not store the header value, so this note does not claim the 17 values were re-parsed as a scheme.

The protocol document [mpp.dev/protocol/challenges](https://mpp.dev/protocol/challenges) returned HTTP 200, 163363 bytes, SHA-256 `349bfe0b939ad98ed71361c290c0b1ef549b7f54e13dc2ebda0bad4a17a29aa9`. It says servers send challenges in the `WWW-Authenticate` header using the `Payment` authentication scheme. The Multiple Challenges section shows one HTTP 402 carrying two `WWW-Authenticate: Payment` lines with different `method` values, and it says the client selects one. The string `multi-rail` occurs 0 times in that document. The v5 boolean and the protocol's multiple-challenge example stay in separate sentences.

## Commons batches

Live records: 330, as hashed above.

`research/commons-batch-17/batch-17-units.json` on `main` holds 25 units. All 25 ids are in the live 330.

`research/commons-batch-18/batch-18-units.json` holds 25 units. `publish` is false. 0 of those 25 ids are in the live 330. The file was written when the catalog snapshot was 305 records, and its `pipeline_if_batch_17_published` object says from 330 to 355. Batch 17 is now inside the live 330. Adding the unpublished batch 18 ids to that live catalog is 330 plus 25, which is 355.

The measured pipeline is 355. The starting claim of 380 does not match 330 plus the 25 unpublished batch 18 ids.

## Experiments this run can cite

A complete EXP-001 through EXP-017 roster was not in the sources fetched here. `https://neomorphic.io/lab/experiments` and `https://api.neomorphic.io/api/lab/v1/experiments` both returned HTTP 404. The index below is the set with a citation.

| Id | Lane | What the source says |
| --- | --- | --- |
| EXP-001 | live_production | GET [the doctor route](https://api.neomorphic.io/api/lab/v1/doctor) returned HTTP 200, 1348 bytes, SHA-256 `c8b0705425d77d78c6e15a380568adfd70caec21941a6673dbe657ad7df87695`. `experiment.id` is EXP-001. Title: In-Path Protocol Doctor and Dated Proof Badges. `status` is `building`. `mounted` is true. `latestMeasured` is null. This note records no hit count and no receipt from that body. |
| EXP-013 | file_on_main | `docs/launch-386/STATE-OF-AGENT-PROTOCOLS-386.md` uses this label for the 254-target artifact `2026-12-03-v3` read at 2026-12-03T09:54Z. The live index markdown fetched this run does not contain the string. |
| EXP-014 | file_on_main | `research/x-cohort-v1/cards.json` names EXP-014 Receipt Verifier as a pilot integration target. |
| EXP-016 | file_on_main | `experiments/fix-your-score-v1/top-20-handback-cards.json` is EXP-016. Loop method x-twitter-agentic-research v1.6. Index method on those cards: v1.5. |

## x-twitter-agentic-research stamps that have a source

| Stamp | Source read for this note | Role in that source |
| --- | --- | --- |
| v1.1 | `research/x-cohort-v1/REPORT.md` | Named as the upgrade target. That report's user agent is `Pilot-XResearch-v1/1.0`, which is a different string. |
| v1.2 | `conformance-index/index-2026-12-03.json` | Research method on the 186-target index. |
| v1.3 | `research/x-cohort-v2/REPORT.md` | Method line of cohort v2. |
| v1.4 | `conformance-index/index-2026-12-03-v3.json` | Research method on the 254-target index. |
| v1.5 | `conformance-index/index-2026-12-03-v4.json` | Research method on the 386-target index. |
| v1.6 | `experiments/commercial-cors-audit-v1/results-2026-12-03.json` | Commercial CORS audit. The launch notes on `main` use v1.6 for the live_production versus file_on_main split and for posted false. |
| v1.7 | v5 probe on pull request 77 | Research method on the 905-target index. Also the method line on Commons batch 18 and cohort v4. |

The sources read for this note do not contain the method stamp `x-twitter-agentic-research v1.0` or `x-twitter-agentic-research v1.8`. This compendium does not invent either stamp.

## What the index file holds

[COMPENDIUM-INDEX.json](COMPENDIUM-INDEX.json) repeats the lane figures, the nine actions, the 31 skills with download status, the four Marketplace repositories, the three registry servers, the three Pilot WebMCP surfaces, the four cited experiments, the Commons pipeline of 355, and the research-method stamps. `posted` is false.

posted: false

Contact: contact@neomorphic.io
