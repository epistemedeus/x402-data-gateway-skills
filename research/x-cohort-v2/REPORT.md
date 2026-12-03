# X research cohort v2

Unpaid research packet for `epistemedeus/x402-data-gateway-skills`. Base commit `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e` (merged PR 55, the 186 endpoint Conformance Index v2). Contact for every probe is `contact@neomorphic.io`. Nothing was paid. No payment header was sent. No post, issue, or install was sent. This packet does not edit `conformance-index/`.

The packet has two sibling files: `cards.json` (8 Lane A cards, 4 Lane B cards) and `new-targets-50.json` (67 live endpoints). Adding those 67 URLs to the 186 would make 253 targets.

## Evidence tiers

- Tier 1: this run fetched the bytes, or a public HTTP API in this run returned the JSON field.
- Tier 2: an official spec, changelog, or docs page returned HTTP 200.
- Tier 3: an X post. A Tier 3 sentence is a signal. It is not a count, a price, or a receipt.

## Probe rules

Research method: x-twitter-agentic-research v1.3.

Catalog reads finished before any X keyword search. Order, from the run log:

1. CDP Bazaar list and search, starting `2026-12-03T05:08:31Z`.
2. Official MCP Registry `updated_since`, `2026-12-03T05:08:39Z`.
3. GitHub release lists, `2026-12-03T05:08:39Z` through `2026-12-03T05:08:41Z`.
4. A2A registry, skills.sh, ClawHub, and the Actions Marketplace HTML, still before X.
5. Unpaid GET probes of those catalog URLs.
6. X full-archive search, then one hop on each `t.co`.

Every probe was HTTP/1.1, redirects not followed, method GET, HEAD, or OPTIONS. Request headers on every probe:

- `User-Agent: Pilot-XResearch-v2/1.0 (contact@neomorphic.io)`
- `X-Pilot-QA: 1`
- `Accept-Encoding: identity`
- `Connection: close`

OPTIONS probes also sent `Origin: https://example.com`, `Access-Control-Request-Method: GET`, and `Access-Control-Request-Headers: payment-signature`.

Three sizes are stored for every selected 402:

1. Raw line bytes. The on-wire payment header line, in the casing the server sent, including the CRLF.
2. Value bytes. The bytes after the colon and the single following space. Every selected 402 had that space.
3. Header block bytes. The status line, every header line, and the blank line.

The reconstructed line is the 18 byte prefix `PAYMENT-REQUIRED: `, plus the value, plus CRLF. On every selected 402 the reconstructed length equals the raw line length. A host named `ai-akari.ai` was not requested. A response with `x-vercel-error: DEPLOYMENT_DISABLED`, or a parked-domain body, was not kept.

No URL in the 67 is a URL already in `conformance-index/targets.json`. Three hosts in the 67 already have a different URL in that file: `api.bitrefill.com`, `begad.ae`, and `crypto.apitoll.cloud`. The other 51 hosts are new.

## Dual lane

Philosophy Section 10a. Lane A, Validated Core, is what the wire and the official documents support building now. Lane B, Open Possibilities, is a lab item for the next day or two. A missing paid receipt, a small price, or the absence of a named buyer does not drop a Lane B item. The Tier 3 counts are not copied into the verifier as facts.

## extensions.bazaar indexing

Tier 2. `GET https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md` returned HTTP 200, 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`. The extension sits on the 402 `extensions` object. `info` carries the discovery data. `schema` is the JSON Schema for `info`. HTTP input is `type: http` plus `method`. The same file says facilitators are not expected to read the v1 `outputSchema` field.

Tier 2. `GET https://docs.cdp.coinbase.com/x402/seller/get-discovered.md` returned HTTP 200, 16949 bytes, SHA-256 `933f03c281545f6501c35152089edad1da63286929f2707ac56f4cad4e50752b`. The page says there is no registration form. Indexing starts when a paid call settles through the CDP Facilitator with `paymentPayload.extensions.bazaar` and `paymentPayload.resource`. The x402.org facilitator catalog is a different list. The validate route on that page is `POST /platform/v2/x402/validate`. This run did not POST, so validation was not called. The page also says:

- A resource is screened for prompt-injection text before it is listed.
- `processing` on `EXTENSION-RESPONSES` does not mean the row is already listed. Indexing can take up to 15 minutes.
- A description over 500 characters is rejected on verify and settle.
- A resource with no settlement for 30 days is removed.
- An endpoint that stops returning HTTP 402 is removed.
- Bare UUID, address, and transaction-hash path segments collapse to one template.
- The same page says the Bazaar lists more than 23,000 resources.

Tier 1. `GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=http&limit=100&offset=0` returned HTTP 200, 355923 bytes, SHA-256 `75fef0ae11f23df7684e08240b05cf81fa9b917f1a88e3b557b6d2cdfb61a131`, `x402Version` 2, `pagination.total` 92725, `pagination.limit` 100, 100 items. The same request with `offset=20` returned that same SHA and `pagination.offset` 0. Later offsets 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 40000, 60000, 80000, and 90000 each returned 100 items. Across the unique resource URLs in those pages plus the search pages below, 1377 rows were kept. All 1377 had `extensions.bazaar.info`, `extensions.bazaar.schema`, and `info.input.type` `http`. All 1377 had a payee field. Networks in that sample: `eip155:8453` 1339, `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp` 29, `eip155:42161` 5, `eip155:84532` 2, legacy name `base` 2. Two descriptions were longer than 500 characters: `api.geoprimitives.dev` at 4569, and `api.hergertsynthora.com` at 638. The API total 92725 and the docs sentence "more than 23,000" are both what those responses said. This packet does not average them.

Tier 1. Search `GET /platform/v2/x402/discovery/search` returned HTTP 200 for `receipt` (20 rows, `partialResults` true), `invoice` (17), `agent card` (13), `mcp` (14), `onchain transaction` (1), and `storefront` (14). A search with `query=solana` and `network=solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp` returned HTTP 200, 7 resources, and every `accepts` network in that body was `eip155:8453`.

Tier 1. Of the 28 selected 402s, 26 carried `extensions.bazaar` with a schema object. Two did not: t12 `api.anchor-x402.com` (bazaar present, schema absent, catalog row for that URL had schema and `input.method` POST) and t21 `surf.cascade.fyi` (schema absent). The catalog row can show a schema that the fresh 402 header does not.

`GET https://x402.org/facilitator` returned HTTP 404, 56324 bytes. That path is not the separate catalog named in the seller doc.

## Directory counts, exact token

Tier 1. `GET https://skills.sh/api/search?q=x402` returned HTTP 200, `searchType` `fuzzy`, `count` 100, 100 rows. 46 rows have the token `x402` in `id` or `name`. 54 do not. The largest installs number on the page is 16683 on `okx/onchainos-skills/okx-agent-payments-protocol`, which does not contain the token. That number is not an x402 install count. The largest exact row is `affaan-m/ecc/agent-payment-x402` at 11362. `coinbase/agentic-wallet-skills/x402` is 3018.

Tier 1. `GET https://skills.sh/api/search?q=x402-cors-and-tags-check&owner=epistemedeus`, and the same shape for `mcp-wire-check` and `a2a-card-lint`, each returned HTTP 200 and a skills array of length 0. No installs value was attached. The collector change in this branch uses that same URL shape for every `skills/*/SKILL.md` on main, and it refuses a row whose id or name is not the queried skill.

Tier 1. `GET https://clawhub.ai/api/v1/search?q=x402` returned HTTP 200 and 10 results. All 10 contain the token `x402` in the slug or the display name. Slug `x402-2` has 1855 downloads. Slug `x402` has 1733 downloads.

Tier 1. `GET https://github.com/marketplace?type=actions&query=x402` returned HTTP 200, 465121 bytes, 20 `/marketplace/actions/` slugs. 12 contain `x402`: `aether-x402-preflight-audit`, `paygate-x402-crypto-checkout-gate`, `x402-conformance`, `x402-conformance-check`, `x402-doctor-check`, `x402-endpoint-compliance-validator`, `x402-endpoint-validator`, `x402-lint`, `x402-lint-by-alalanet`, `x402-manifest-check`, `x402-surface-check`, `x402check-endpoint-preflight`. None of those actions was run. `GET https://api.github.com/search/repositories?q=x402+in:name&sort=updated` returned `total_count` 5601. That is a repository search total, not an endpoint count.

## GitHub releases and the MCP registry

Tier 1. Release lists for `x402-foundation/x402`, `coinbase/x402`, and `coinbase/cdp-sdk` returned HTTP 200 and a 2 byte body, an empty array. `modelcontextprotocol/registry` and `modelcontextprotocol/servers` each returned 5 releases. The https URLs in those notes were Claude artifact links and a Node.js security blog. None of them is in the 67.

Tier 1. `GET https://registry.modelcontextprotocol.io/v0.1/servers?updated_since=2026-11-15T00:00:00Z&version=latest&limit=100` returned HTTP 200, 79120 bytes, SHA-256 `7f0b0f8a78776117274b9b267129921dcb6a26b575ca616478e52010785f2032`, 100 servers, and a next cursor. Three further pages also returned 100 servers. A later pass probed 40 `streamable-http` remotes that were not already in the 186. 33 answered as a live MCP endpoint (HTTP 200 JSON, 401 JSON, or 405 with `Allow` containing POST). 16 of those are in the 67 (t29 through t44).

Tier 1. `GET https://a2acards.com/registry/summary.json` returned HTTP 200, 267098 bytes, SHA-256 `0e4704c8a37939d071c59462a2af0750f787263b82f3ae399ca9080e60f2f2f8`, `generatedAt` `2026-12-02T02:41:09.457Z`, `total` 207, `stats.online` 205. 173 online `cardUrl` values were not in the 186. This run probed 24 of them, skipping `workers.dev`. All 24 returned HTTP 200 JSON with a name and a non-empty skills array. Six of those are in the 67, plus nine sibling cards from hosts in this packet.

## Sixty-seven live endpoints

`new-targets-50.json` holds the status line, the three sizes, the body SHA-256, and the flags. All 67 are Tier 1. All 67 have a complete body. `verified_live_count` is 67.

| Protocol | Count | What "live" means here |
| --- | ---: | --- |
| x402 | 28 | HTTP 402 and a payment header that decoded as base64 JSON |
| mcp | 16 | HTTP 200 JSON, 401 JSON, or 405 with `Allow` containing POST, from a registry remote |
| a2a | 15 | HTTP 200 JSON with a name and a non-empty skills array |
| storefront | 8 | HTTP 200 text: 7 `llms.txt` documents and 1 `auth.md` |

The 28 payment lines all used CRLF and a single space after the colon. Seven reconstructed lines are over 8190. Nine header blocks are over 8190. Two of those nine have a line at or under 8190 (t22 at header 8340 and line 7468, t24 at header 10045 and line 7560). Eleven tag counts are over 5. Seven bodies are the two bytes `{}`, SHA-256 `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a`.

Selected rows. Body hashes are on each object in `new-targets-50.json`.

| Id | Line | Value | Header block | Tags | Network | Amount | URL |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| t01 | 12656 | 12636 | 13236 | 5 | eip155:8453 | 5000 | `https://api.geoprimitives.dev/v1/marine/depth` |
| t16 | 11604 | 11584 | 11973 | 0 | eip155:8453 | 20000 | `https://solpulsedata.duckdns.org/v1/dipscan?min_score=60` |
| t02 | 11324 | 11304 | 11970 | 5 | eip155:8453 | 5000 | `https://onchainpulse.theaslangroupllc.com/api/facet/honeypot` |
| t03 | 11228 | 11208 | 11880 | 5 | eip155:8453 | 1000 | `https://fathom-api.mioku-fathom.workers.dev/v1/assess` |
| t07 | 5380 | 5360 | 5648 | 15 | eip155:8453 | 10000 | `https://websearch.use.x402atlas.com/search` |
| t19 | 3648 | 3628 | 4670 | 12 | solana mainnet | 10000 | `https://whaletape.xyz/coverage` |
| t12 | 3120 | 3100 | 3298 | 4 | eip155:8453 | 1000 | `https://api.anchor-x402.com/v1/price/token` |
| t15 | 4640 | 4620 | 5105 | 5 | eip155:8453 | 1000000000 | `https://api.bitrefill.com/x402/invoice/pay` |
| t23 | 3600 | 3580 | 5547 | 5 | eip155:42161 | 5000 | `https://liquidvision.app/api/v1/hl/whales` |
| t13 | 6496 | 6476 | 7515 | 5 | eip155:84532 | 10000 | `https://omniterminal.app/api/x402/v1/news` |
| t24 | 7560 | 7540 | 10045 | 5 | eip155:8453 | 5000 | `https://api.vextorium.com/v1/mcp-inspect` |

t15 asset is `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, scheme `upto`, `maxTimeoutSeconds` 1800, bazaar input method POST. The amount is the challenge maximum, not a settled payment. t18, t19, t20, t21, t22, and t25 use the Solana USDC mint `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`. t21 keeps the literal colon segment `:ref` that the catalog and the resource URL both used. t23 asset is `0xaf88d065e77c8cC2239327C5EDb3A432268e5831` on `eip155:42161`. t13 and t14 are Base Sepolia, `eip155:84532`, inside the production discovery list.

CORS notes from the OPTIONS pass on the 28:

- t12 anchor OPTIONS 200 allows `payment-signature`. The 402 expose list is absent, and the bazaar schema is absent.
- t13 omniterminal OPTIONS 204 exposes `PAYMENT-REQUIRED` and `PAYMENT-RESPONSE` and allows `PAYMENT-SIGNATURE`.
- t06 readfetch OPTIONS returned HTTP 402. The preflight itself is a payment challenge.
- t01 geoprimitives OPTIONS returned HTTP 404.
- t16 SolPulse dipscan OPTIONS returned HTTP 400 and allows `payment-signature`.
- t21 surf GET expose list names `PAYMENT-REQUIRED`, `PAYMENT-RESPONSE`, and `Payment-Receipt`. Naming that header on an unpaid 402 is not a receipt.

## High-ticket bar

The bar is a verified spend of 10 USD or more. A verified spend is a receipt, an invoice document, or an on-chain read. A 402 `amount` is a price. It is not a receipt.

Verified receipts at or above 10 USD: 0. Nothing was added to fill the count.

Tier 1. The only selected challenge whose amount is at least 10000000 base units of asset `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` is t15, scheme `upto`, amount `1000000000`. Cohort v1 read that asset as USDC with 6 decimals. This run did not repeat that lookup. The amount is a listed maximum. The body is not a settlement. Two catalog URLs at amount `10000000`, `www.api-xpay.com/x402/rewrite` and `www.api-xpay.com/x402/keywords`, returned HTTP 404. A third catalog URL at that amount, `www.api-xpay.com/x402/sentiment`, was not probed.

Tier 1. The Hivepunk proof at `https://raw.githubusercontent.com/HivemindOS-Agents/hivepunk-632/main/proofs/reppo/eval-cmx4743m0000208kzj9k05e61.json` returned HTTP 200, 824 bytes, SHA-256 `7494f26ff0c6ce1f2c5f1885ec3df57653f33b37a9f8fc9490a08b31bf7b7261`. It has `creditsCharged` 440 and a `settlementTx` URL on BaseScan. It has no USDC amount. `GET` of that BaseScan URL, and of four other transaction URLs from the second X search, returned HTTP 403 with title `Just a moment...`. Blockscout `GET /api/v2/transactions/<hash>` for the Hivepunk hash also returned HTTP 403. The chain amount was not read.

Tier 3. Posts in the X search named settlement counts and dollar figures, including a retry anecdote and a one-day total. Those figures are not in the verified count. After `t.co` expansion, 7 of 30 links in the first batch and 2 of 10 links in the transaction batch were dropped: `pic` was not the host, but the path contained `/photo/` or `/video/`. A plain status URL was not treated as an endpoint.

## X follow-up that did produce a wire row

Tier 1. One expanded link was `https://solpulsedata.duckdns.org/`. The HTML table says Solana mainnet and lists `GET /v1/dipscan` at 0.02 USD and `GET /v1/levels` at 0.01 USD. The unpaid 402s say `eip155:8453`, asset the Base USDC address above, amount `20000` on dipscan and `10000` on levels. Dipscan line is 11604. `GET /.well-known/agent-card.json` on that host returned HTTP 403. `GET /llms.txt` returned HTTP 200 and is t61.

## What to change in v1.4

Three upgrades for x-twitter-agentic-research v1.4, from this run:

1. Keep the exact token rule on every directory count. On the skills.sh page, 54 of 100 rows and the installs number 16683 do not belong to the query token. The collector in this branch already applies that rule to `skills/*/SKILL.md` on main.
2. Score `extensions.bazaar` on the fresh 402, not only on the catalog row. Record whether `info` and `schema` are both present. Keep the three header sizes. A catalog description over 500 characters can sit next to a payment line over 8190, as t01 does. Leave the validate route uncalled. It is POST.
3. Expand every `t.co` with one HEAD or GET and then drop `pic.x.com`, `/photo/`, and status-media paths before a number can enter a card. Keep the 10 USD receipt bar at the number of receipts, invoices, or chain reads that clear it. This run's number is 0. A 402 amount does not increment it.

## Lane index

Lane A, Validated Core (8): A1 bazaar indexing, A2 header bytes, A3 tag cap, A4 network mix and the vextorium mismatch, A5 exact directory tokens, A6 the 10 USD bar at 0, A7 sibling cards and storefronts, A8 the three v1.4 upgrades. A1 is Tier 2 plus Tier 1. The other seven are Tier 1.

Lane B, Open Possibilities (4): B1 Tier 3 settlement talk stays out of the bar, B2 catalog URL drift, B3 SolPulse network text versus the Base 402, B4 anchor and surf schema gaps. B1 is Tier 3. The other three are Tier 1.

Full text, the next build, and the 72 hour metric for each card are in `cards.json`.
