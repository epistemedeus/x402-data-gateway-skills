# X research cohort v3

Unpaid research packet for `epistemedeus/x402-data-gateway-skills`. Contact for every probe is `contact@neomorphic.io`. Nothing was paid. No payment header was sent. No `tools/call` was sent. No post, issue, or install was sent.

The packet has two files here: this report and `cards.json` (8 Lane A cards, 4 Lane B cards). The live index this run wrote is `conformance-index/index-2026-12-03-v4.json` and `conformance-index/INDEX-2026-12-03-V4.md`.

## Evidence tiers

- Tier 1: this run fetched the bytes, or a public HTTP API in this run returned the JSON field.
- Tier 2: an official spec or docs page returned HTTP 200.
- Tier 3: an X post. A Tier 3 sentence is a signal. It is not a count, a price, or a receipt.

## Probe rules

Research method: x-twitter-agentic-research v1.5.

Philosophy Section 10a. Lane A, Validated Core, is what the wire and the official documents support building now. Lane B, Open Possibilities, is a lab item for the next day or two. A missing paid receipt does not drop a Lane B item. Tier 3 counts are not copied into the verifier as facts.

Order in this run:

1. CDP Bazaar discovery pages, Official MCP Registry `version=latest`, and the A2A registry summary.
2. Unpaid probes of those URLs, then a re-probe of the 254 URLs in artifact `2026-12-03-v3`.
3. `/.well-known/x402` on hosts that returned HTTP 402, then the query-complete URLs those manifests declared.
4. One X full-archive search after the catalogs and the probes.

Endpoint probes used `User-Agent: NeomorphicConformanceIndex/1.0 (contact@neomorphic.io)`, `X-Pilot-QA: 1`, and `Accept-Encoding: identity`. GET, HEAD, and OPTIONS came from the index probe. One POST was allowed only for MCP Streamable HTTP: JSON-RPC `initialize` with `protocolVersion` `2025-03-26`. The body did not contain `tools/list` or `tools/call`. A Base `eth_call` of `decimals()` on the USDC contract was a read, not a payment.

A response with `x-vercel-error: DEPLOYMENT_DISABLED`, or a parked-domain body, was not kept. This run filtered 0 dead hosts. Candidate URLs whose path contained `/photo/` or `/video/`, or whose host was `pic.x.com` or a `twimg` host, were not probed. The two inherited literal colon paths already in the v3 index, `x402.asterpay.io` `/:address` and `surf.cascade.fyi` `/:ref`, were re-probed because those servers answer that literal path.

## Index scale

Artifact `2026-12-03-v3` held 254 targets. This run re-probed them and kept 132 new live endpoints. The v4 file has 386 targets. HTTP status was observed for 383. Three inherited URLs had no HTTP status this run (one TLS failure, two timeouts) and stay in the file as transport failures. Unique live verified endpoints, counted as a non-null HTTP status from this run: 383.

| Protocol | v3 targets | v4 targets | New live |
| --- | ---: | ---: | ---: |
| x402 | 88 | 139 | 51 |
| mcp | 79 | 117 | 38 |
| a2a | 61 | 95 | 34 |
| storefront | 26 | 35 | 9 |

v4 verdicts: PASS 117, WARN 112, FAIL 157. MCP PASS is 30, of which 10 are new URLs and 20 are URLs that were already in v3. The v3 file had 1 MCP PASS. The change is the initialize score, described below.

## Base mainnet leaders and the 30-day list

Tier 2. `GET https://docs.cdp.coinbase.com/x402/seller/get-discovered.md` returned HTTP 200, 16949 bytes, SHA-256 `933f03c281545f6501c35152089edad1da63286929f2707ac56f4cad4e50752b`. The page says a resource with no settlement for 30 days is removed, and an endpoint that stops returning HTTP 402 is removed. This run did not call the validate route. It is POST.

Tier 2. The bazaar extension spec returned HTTP 200, 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`.

Tier 1. Discovery pages at offsets 300 and 92000 both returned `pagination.total` 92923, `x402Version` 2, and `pagination.offset` equal to the offset that was requested. Across 20 pages, 1989 rows had an `eip155:8453` accept. Every one of those rows had `quality.lastCalledAt`. Relative to 2026-12-03, zero of those timestamps were older than 30 days. None of the sampled item keys was a transaction, receipt, or settlement hash.

Tier 1. `eth_call` `decimals()` on `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` at `https://mainnet.base.org` returned HTTP 200 and the integer 6. For that asset on `eip155:8453`, amount `20000` is 0.02 USD, amount `10000` is 0.01 USD, amount `50000` is 0.05 USD, and amount `1000` is 0.001 USD. A catalog call count times a price is not a receipt and is not computed here.

The fresh 402s with the highest `l30DaysUniquePayers` in the probed set:

| Payers | Calls | Amount | Line | Value | Full header | Verdict | URL |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 64 | 64 | 20000 | 5200 | 5180 | 8805 | FAIL | `https://api.onesource.io/standard/v1/vaults/current` |
| 62 | 62 | 20000 | 6836 | 6816 | 10868 | FAIL | `https://api.onesource.io/standard/v1/auctions/current` |
| 61 | 61 | 20000 | 7312 | 7292 | 11064 | FAIL | `https://api.onesource.io/standard/v1/backing/current` |
| 58 | 138 | 1000 | 6208 | 6188 | 7929 | PASS | `https://api.loyalspark.online/x402-gateway/recipient-mcp-tools/list_p2p_offers` |
| 15 | 433 | 50000 | 6172 | 6152 | 8022 | PASS | `https://api.nansen.ai/api/v1/smart-money/netflow` |

The three OneSource resources share payTo `0x52E29e0d2Aa49bfBfC548C0A9F2196F4aa51f3ea`, network `eip155:8453`, and the Base USDC asset. Vaults has a raw line of 5200, which is inside the 6500 PASS band, and a full header of 8805, which fails the 8190 block cap. The line and the full header are different measurements.

## 0.05 USD micro-wedges

These resources are still in the Bazaar, so the seller doc's 30-day removal rule has not dropped them. The fresh 402 is the price. Selected Base USDC rows at amount `50000`:

| Calls | Payers | Last called | Line | Tags | Verdict | URL |
| ---: | ---: | --- | ---: | ---: | --- | --- |
| 1013 | 2 | 2026-12-03T01:57:22.779Z | 2884 | 5 | FAIL | `https://api.kadec0.xyz/v1/startup-domain-check` |
| 433 | 15 | 2026-12-03T06:30:49.437Z | 6172 |  | PASS | `https://api.nansen.ai/api/v1/smart-money/netflow` |
| 80 | 13 | 2026-12-02T13:23:14.836Z | 2732 | 8 | FAIL | `https://x402.glassnode.com/v1/metrics/market/mvrv` |
| 17 | 4 | 2026-12-01T12:35:20.489Z | 11416 | 10 | FAIL | `https://hotels.use.x402atlas.com/search` |

Nansen is a clean challenge: HTTP 402, line 6172, value 6152, full header 8022, bazaar info and schema both present, no findings. Kadec0's only finding is the missing CORS expose list. Glassnode fails the tag cap of 5 (8 tags) and CORS. Hotels fails the line cap, the value cap, the tag cap, CORS, and the full header cap. A 0.05 USD price does not imply a small header.

Of the 51 new HTTP 402 endpoints, 48 used Base USDC and an amount under 1000000 base units. 32 of those were amount `50000`. All 51 had `extensions.bazaar` info and schema in the fresh PAYMENT-REQUIRED header.

Two catalog amounts did not match the fresh header. `agentalog.com/api/x402/check` was catalog amount `50000` and wire amount `10000`, and the wire scored PASS. `okfindex.com/api/x402/legislation` was catalog amount `50000` and wire amount `10000`. The wire amount is the price.

## Manifest query-complete URLs

`GET /.well-known/x402` ran for 90 hosts that had returned HTTP 402. 65 returned HTTP 200. 46 declared at least one concrete https URL. 8 declared a URL that already included a query string. 11 of those query-complete URLs were not already in the index. All 11 returned HTTP 402 with bazaar info and schema. Examples: `wiki.use.x402atlas.com/top-pages/en?date=2026-11-17&limit=5` and `crypto.apitoll.cloud/v1/crypto/price?coins=BTC%2CETH%2CSOL`. The fresh 402 used the manifest query, not a query this run invented.

Across every retained HTTP 402, bazaar info plus schema was present on 127 of 133 (95.5%). The 6 that were not ready were already in the v3 set. The 51 new 402s were 51 for 51.

## MCP initialize

53 MCP endpoints returned GET 405 with `Allow` containing POST (50) or GET 200 `text/event-stream` (3). Each received one initialize POST. 38 returned a JSON-RPC result with `protocolVersion` `2025-03-26`, a capabilities object, and `serverInfo.name`. 30 of those 38 scored PASS. 8 stayed WARN because another warning remained, usually a missing `isLatest` flag. 9 returned a JSON-RPC error. 6 returned HTTP without a JSON-RPC object. `tools/call` sent: 0.

`https://0miss.ai/mcp` is one accepted case. GET is still HTTP 405, which is what Streamable HTTP does when the client did not open an event stream, and initialize selected `2025-03-26`. The v4 verdict is PASS. Scoring that URL as WARN for `method_not_allowed` alone would hide a server that already speaks the handshake.

Official MCP Registry, eight pages, `version=latest`: 800 servers with `isLatest` true, 695 unique `streamable-http` remote URLs in those pages. 38 new remotes answered as a live MCP endpoint (HTTP 200, 401, 403, 405, 406, or 415). This run did not fetch a ninth registry page, so 800 is the page sample, not a claim that the registry ends there.

## webmcp_detected

The fifth dimension reads the fetched page source for canonical `document.modelContext` and deprecated `navigator.modelContext`. It does not run JavaScript and it does not register a tool. 100 pages were fetched. 89 returned HTTP 200 and were not dead hosts. 82 had neither string. 2 had only the document form: `https://webmachinelearning.github.io/webmcp/` and `https://github.com/webmachinelearning/webmcp`. 5 had both strings. 0 had only the navigator form.

`https://laso.finance/` returned HTTP 200, 42163 bytes on a confirming GET, and the HTML says the page registers in-page tools with `document.modelContext`, falling back to the older `navigator.modelContext` alias. That is a production agentic site, not the spec. `https://developer.chrome.com/docs/ai/webmcp/updates` also contains both strings. The prior 30-site pass was 0 of 30. This pass is 89 live pages, 7 of which name at least one of the two APIs, and it keeps the two APIs in separate booleans.

## Directories

Tier 1. `GET https://skills.sh/api/search?q=x402` returned HTTP 200, `searchType` `fuzzy`, `count` 100, 100 rows. 46 rows have the token `x402` in `id` or `name`. 54 do not. The largest installs value on the page is 16688 on `okx/onchainos-skills/okx-agent-payments-protocol`, which does not contain the token. That number is not an x402 install count. The largest exact row is `affaan-m/ecc/agent-payment-x402` at 11362.

Tier 1. `GET https://clawhub.ai/api/v1/search?q=x402` returned HTTP 200 and 10 results. All 10 contain the token in the slug or the display name. Slug `x402-2` has 1855 downloads. Slug `x402` has 1734 downloads.

Tier 1. `GET https://github.com/marketplace?type=actions&query=x402` returned HTTP 200 and 20 action slugs. 12 contain `x402`. None of those actions was run. `GET https://api.github.com/search/repositories?q=x402+in:name&per_page=1` returned `total_count` 5604. That is a repository search total, not an endpoint count.

Tier 1. `GET https://www.pulsemcp.com/` returned HTTP 200, 77721 bytes. `GET https://api.pulsemcp.com/v0beta/servers?limit=5` returned HTTP 410 Gone. The official registry is the live list. That PulseMCP beta path is not a live mirror on this date.

Tier 1. `GET https://agents.md/` returned HTTP 200, 81690 bytes. The page description says AGENTS.md is a simple, open format for guiding coding agents, used by over 60k open-source projects. That sentence is the page's claim. This run did not count repositories.

## High-ticket bar

The bar is a verified spend of 10 USD or more. A verified spend is a receipt, an invoice document, or an on-chain read of a transaction. A 402 amount is a price. A Bazaar `l30DaysUniquePayers` value is a catalog field.

Verified receipts at or above 10 USD: 0. Nothing was added to fill the count.

Tier 3. After the catalogs and the probes, `search_posts_all` for `x402 (bazaar OR settlement OR settled)` returned 10 posts. The newest `created_at` in that response is `2026-12-03T08:54:44Z`. The posts name settlement and dollar figures. Those figures were not copied. `t.co` links in those posts were not added to the index. Profile image hosts on `pbs.twimg.com` were not probed as endpoints.

## Lane index

Lane A, Validated Core (8): A1 Base leaders and the 30-day list, A2 the 0.05 USD micro-wedges, A3 the three header sizes, A4 fresh bazaar schema and manifest queries, A5 initialize scoring, A6 the 10 USD bar at 0, A7 tag cap and CORS on the micro-wedges, A8 network mix on the fresh 402. All eight are Tier 1. A1 also cites the Tier 2 seller page.

Lane B, Open Possibilities (4): B1 registry to PulseMCP, B2 exact-token directories, B3 WebMCP canonical versus deprecated, B4 AGENTS.md and the Actions marketplace. All four are Tier 1. B3's X-adjacent distribution note stays off the receipt counter.

Full text, the next build, and the 72 hour metric for each card are in `cards.json`.
