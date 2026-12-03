# X research cohort v1

Unpaid research packet for `epistemedeus/x402-data-gateway-skills`. Base commit `946f3005c1eafe3218aead578fced923d4c577b8`. Contact for every probe is `contact@neomorphic.io`. Nothing was paid. No payment header was sent. No post, issue, or install was sent.

The packet has two sibling files: `cards.json` (9 Lane A cards, 5 Lane B cards) and `new-50-endpoints.json` (50 live endpoints).

## Evidence tiers

Every claim below is tagged.

- Tier 1: this run fetched the bytes, or a public HTTP API in this run returned the JSON field.
- Tier 2: an official spec, changelog, blog, or GitHub raw file returned HTTP 200.
- Tier 3: an X post. A Tier 3 sentence is a signal. It is not used as a count, a price, or a receipt.

Blockscout returned HTTP 403 to the required user agent. This run did not send `eth_getCode`, because that call is a POST. Sourcify and DeFiLlama GETs are Tier 1 observations of those HTTP APIs.

## Probe rules

Every probe was HTTP/1.1, redirects not followed, method GET, HEAD, or OPTIONS. Request headers on every probe:

- `User-Agent: Pilot-XResearch-v1/1.0 (contact@neomorphic.io)`
- `X-Pilot-QA: 1`
- `Accept-Encoding: identity`
- `Connection: close`

OPTIONS probes also sent `Origin: https://example.com`, `Access-Control-Request-Method: GET`, and `Access-Control-Request-Headers: payment-signature`.

Three sizes are stored separately for every 402:

1. Raw line bytes. The on-wire payment header line, in the casing the server sent, including the CRLF at the end. Every selected 402 used CRLF, and every value had a single space after the colon.
2. Value bytes. The bytes after that space.
3. Full header bytes. The status line, every header line, and the blank line.

The reconstructed line is the 18 byte prefix `PAYMENT-REQUIRED: `, plus the value, plus CRLF. That is the length compared with 8190. A response with `x-vercel-error: DEPLOYMENT_DISABLED`, or a parked-domain body, is not in the 50.

No URL in the 50 appears in `research/wave-9-commons-batch15/` or as a URL string already on this base commit. `gas.apitoll.cloud` and `edgar.apitoll.cloud` are different hosts from `news.apitoll.cloud`. `wiki.use.x402atlas.com` and `headers.use.x402atlas.com` are different hosts from `twitter.use.x402atlas.com`.

## Dual lane

Lane A is what the wire and the official documents support building now. Lane B is a 24 to 72 hour lab item. A missing paid receipt, a small price, or the absence of a named buyer does not drop a Lane B item. The Tier 3 counts are still not copied into the verifier as facts.

## Axis 1. Receipt schemas

### x402 SettlementResponse (Tier 2)

`GET https://raw.githubusercontent.com/x402-foundation/x402/main/specs/x402-specification-v2.md` returned HTTP 200, 39012 bytes, SHA-256 `c0c94b8cc8ed6b95ebc85c893277b6259a8ff92c0545d746c9574a1682ccb1a5`.

`PAYMENT-RESPONSE` is base64 JSON. Required fields: `success`, `transaction`, `network`. Optional fields: `errorReason`, `errorMessage`, `payer`, `amount`, `extensions`. `transaction` may be an empty string when nothing was broadcast. The foundation text says a `settlement_pending` error must carry a non-empty `transaction`. Clients match `errorReason`. They do not match `errorMessage` text.

`GET https://raw.githubusercontent.com/x402-foundation/x402/main/specs/transports-v2/http.md` returned HTTP 200, 10919 bytes, SHA-256 `7f8b046916e78ba02b986a6738c63d757613fa45e2746c8382c5b51e3aad506c`. The three HTTP headers are `PAYMENT-REQUIRED`, `PAYMENT-SIGNATURE`, and `PAYMENT-RESPONSE`. A browser cannot read the first and the third unless `Access-Control-Expose-Headers` names them.

The same spec path on `coinbase/x402` returned HTTP 200, 38469 bytes, SHA-256 `cb66bdef710298233316b02d48fce4a9417ec5449ed9cab7f5d9fe6a454920cd`. The word `errorMessage` does not occur in that file. PayAI's reference page returned HTTP 200 and also has zero occurrences. EXP-014 should pin the foundation hash. Card A7.

### ERC-8004 proofOfPayment (Tier 2, with a Tier 1 contract record)

`GET https://raw.githubusercontent.com/ethereum/ERCs/master/ERCS/erc-8004.md` returned HTTP 200, 24470 bytes, SHA-256 `249dc3d96ad7bbe4afd25cacd14be942eb87751abcf1608bab19a610f3c3f8a9`. `proofOfPayment` sits in the optional off-chain feedback file:

| Field | Role |
| --- | --- |
| `fromAddress` | payer |
| `toAddress` | payee |
| `chainId` | string, the example is `"1"`, not a CAIP-2 id |
| `txHash` | transaction hash |

The on-chain feedback call stores value, decimals, tags, endpoint, and the file URI plus hash. It does not store these four fields.

Sourcify `GET` for chain `42161` and `0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` returned HTTP 200: `match` `match`, `matchId` `17127822`, `verifiedAt` `2026-02-06T18:12:29Z`. That confirms the Sourcify record. It does not confirm agent id 1704. The X post that named agent 1704 did not include a transaction hash in the fetched text. That agent id stays Tier 3.

### MPP Payment-Receipt (Tier 2)

`GET https://docs.stripe.com/payments/machine/mpp` returned HTTP 200 markdown. MPP is described there as co-authored by Stripe and Tempo. The sample returns `response.challenge` on HTTP 402 and `response.withReceipt` on success. The page uses a 0.50 USD example on the card path and says stablecoin charges can be as low as 0.01 USDC.

`GET https://mpp.dev/protocol/receipts.md` returned HTTP 200, 2250 bytes, SHA-256 `35fc4be8c3d988d63b162d6211a10bc0f30501a6136ea57ce1e57d2792f8bbf9`. The header is `Payment-Receipt`, base64url JSON. Core fields: `method`, `reference`, `status`, `timestamp`. Optional: `externalId`, `fundingCurrency`, `subscriptionId`. Reference shapes in that page: `stripe/charge` is a PaymentIntent id, `tempo/charge` is a transaction hash, `tempo/session` is a channel id and a close receipt may also include `txHash`. The header is optional.

`GET https://mpp.dev/protocol/challenges` returned HTTP 200. The challenge is `WWW-Authenticate: Payment ...`. The credential header defaults to `Authorization` and can be overridden, including to `Payment-Authorization`.

`GET https://docs.stripe.com/payments/machine/x402` returned HTTP 200. It shows a `payment-required` header on HTTP 402 and a PaymentIntent created with `mode: transaction_verification`. It names Base USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` and tells the caller to set `Stripe-Version: 2026-05-27.preview` for that call. No PaymentIntent was created here.

### What the wire showed (Tier 1)

No unpaid GET returned `PAYMENT-RESPONSE` or `Payment-Receipt` as a settlement. That is the expected direction: those headers follow a payment. The 402s did return `PAYMENT-REQUIRED` objects whose keys match the v2 challenge: `x402Version`, `resource`, `accepts`, and often `extensions` and `error`.

Brave is the cleanest paid-flow example that this run could see without paying. Tier 2: the Brave blog at `https://brave.com/blog/search-api-agentic-payments/` returned HTTP 200, dated Nov 12, 2026, and prices LLM Context and web search at 0.005 USD, USDC on Base, with a receipt after settlement. Tier 1: both unpaid paths returned HTTP 402, amount `5000`, asset the Base USDC address above, `maxTimeoutSeconds` 300, empty body, and extension keys `bazaar` and `mppx`. A confirming GET of the web path reproduced line 3688 and showed `mppx.info.method` equal to `GET`. `https://search.agent.s.brave.app/llms.txt` returned HTTP 200 and says this deployment takes the x402 rail only. The `mppx` key is stored. It is not treated as a second rail for sale. OpenAPI on that host lists eight paid GET paths. Two of them are in the 50 (e01, e02).

Sourcify for chain `8453` and the Base USDC address returned `exact_match`, `matchId` `1839631`, `verifiedAt` `2024-08-08T13:59:29Z`. DeFiLlama returned symbol `USDC`, decimals 6, for the same address. 29 of the 30 selected Base challenges use that asset. The exception is e11, which is Solana.

PayAI `GET /supported` returned HTTP 200 and 38 kinds. The list includes legacy names `base` and `solana` and CAIP ids `eip155:8453` and `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp`. `GET https://facilitator.payai.network/.well-known/mcp.json` returned the manifest `network.payai/facilitator` version `2.0.1`, whose remote is `https://facilitator.payai.network/mcp`. That remote returned HTTP 405, `application/problem+json`, 237 bytes, and says the MCP server accepts JSON (the preview is cut at that word). SHA-256 `2cdcd7ddcdb63ac48c0acb343b89f82a3c16852a0e2e418fa9f3f0b27e252b81`. It is e31.

### Field map for EXP-014

| Profile | Wire header | Required identity fields | Amount | Network |
| --- | --- | --- | --- | --- |
| x402 settlement | `PAYMENT-RESPONSE`, base64 | `success`, `transaction`, `network` | optional `amount` | CAIP-2 in `network` |
| ERC-8004 file | off-chain JSON at `feedbackURI` | `fromAddress`, `toAddress`, `chainId`, `txHash` | not in this object | `chainId` string |
| MPP receipt | `Payment-Receipt`, base64url | `method`, `reference`, `status`, `timestamp` | not in the core object | implied by `method` |
| Stripe x402 record | PaymentIntent, not seen on the wire | PaymentIntent id plus tx hash in the doc's example flow | doc does not fix one amount | Base, Tempo, Solana in the doc's table |

`e11` is the Solana case the verifier has to accept: `transaction` may be a Solana signature, `extra.feePayer` is present, and the asset is mint `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`.

## Axis 2. Distribution channels

These are the channels that answered in this run, and the playbook each one supports.

**CDP Bazaar.** Tier 1 catalog read: `pagination.total` is 92730 on the first page of 100. Tier 2 doc, after the old `/x402/bazaar` URL returned 307 to `/x402/buyer/discover-services.md`: a resource shows up after the CDP facilitator settles a payment that includes `paymentPayload.resource`. There is no separate registration step. The playbook is to settle once through CDP, then confirm with the unpaid discovery GET. This packet used the discovery GET only. A text search for `solana` returned Base resources whose paths contain that word. Network filtering has to use the `network` parameter, then the `accepts[].network` field still has to be checked.

**Official MCP Registry.** Tier 2: `updated_since` is documented on `registry.modelcontextprotocol.io` and in the registry changelog, both HTTP 200 in this run. Tier 1: `GET /v0.1/servers?updated_since=2026-12-01T00:00:00Z&version=latest&limit=100` returned 100 servers and a `nextCursor`. 29 of 35 probed remotes answered as live MCP (JSON body, or 405 with `Allow: POST`). The playbook is an incremental sync with `updated_since`, then a GET of `remotes[].url` where type is `streamable-http`. Deprecated rows can remain in the list. This packet kept `status` `active` and `isLatest` true.

**skills.sh.** Tier 1: `GET https://skills.sh/api/search?q=x402` returned `searchType` `fuzzy`, `searchVersion` `algolia`, `count` 100, and 100 rows. 46 rows have `x402` in the id or the name. The largest installs number on the page, 16683, is `okx/onchainos-skills/okx-agent-payments-protocol`, which the fuzzy search returned for this query. The largest id that contains `x402` is `affaan-m/ecc/agent-payment-x402` at 11362 installs. `coinbase/agentic-wallet-skills/x402` is 3018. The playbook is to read this public search, then keep rows whose id contains the token, then confirm with the download URL. The `count` field matches the page size here. It is not a census of every x402 skill.

**ClawHub.** Tier 1: `GET https://clawhub.ai/llms.txt` and `GET https://clawhub.ai/api/v1/openapi.json` and `GET https://clawhub.ai/api/v1/search?q=x402` all returned HTTP 200. The search body has 10 results. Slug `x402` has 1733 downloads. Slug `x402-2` has 1855. Tier 2: `https://docs.openclaw.ai/clawhub/api` returned HTTP 200 and describes public reads of `/api/v1/search` and `/api/v1/skills` without a token. The playbook is that public search, with the canonical skill URL linked back to ClawHub.

**GitHub Actions Marketplace.** Tier 1: `GET https://github.com/marketplace?type=actions&query=x402` returned HTTP 200, 465121 bytes. The HTML payload contains 20 `/marketplace/actions/` slugs. 12 contain `x402`: `aether-x402-preflight-audit`, `paygate-x402-crypto-checkout-gate`, `x402-conformance`, `x402-conformance-check`, `x402-doctor-check`, `x402-endpoint-compliance-validator`, `x402-endpoint-validator`, `x402-lint`, `x402-lint-by-alalanet`, `x402-manifest-check`, `x402-surface-check`, `x402check-endpoint-preflight`. None of those actions was run. The repository search `x402 in:name,description` returned `total_count` 12274. That number is too broad to be a marketplace list. The playbook is to publish an Action whose slug contains `x402`, then confirm the slug is in this HTML payload. Several linters are already there, so a new Action needs a narrower check than the name "x402 lint". The three byte counts and the receipt profiles above are that narrower check.

**AUTH.md and llms.txt.** Tier 1: sibling `GET /auth.md` on 12 bazaar hosts returned no storefront document. A further 14 named `auth.md` URLs, including PayAI, MPP, Stripe docs, ClawHub, and x402.org, returned 404 or 301. `llms.txt` did answer: Brave's agent host, ClawHub, and `mpp.dev/llms.txt` (HTTP 200, 31935 bytes). The playbook that worked is `llms.txt` plus OpenAPI on the same host, then one unpaid GET of a path the OpenAPI lists. The playbook that did not work in this sample is guessing `/auth.md`.

**Bazaar MCP.** `GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/mcp` returned HTTP 405, `Allow: POST`, empty body. It is e32. The doc names tools `search_resources` and `proxy_tool_call`. This run did not POST, so the tools were not called.

## Axis 3. Fifty live endpoints

`new-50-endpoints.json` holds every status line, the three sizes, the body SHA-256, and the flags. All 50 are Tier 1. All 50 have a complete body. `verified_live_count` is 50.

| Kind | Count | What "live" means here |
| --- | ---: | --- |
| x402 | 30 | HTTP 402 and a payment header that decoded as JSON |
| mcp | 16 | HTTP 200, 401, or 405 with a JSON body, an event stream that finished, or `Allow: POST` |
| a2a | 4 | HTTP 200 JSON with `protocolVersion`, `name`, and `skills` |
| auth.md | 0 | No live storefront document in the probes above |

Mix of the 30 x402 rows: 29 use `eip155:8453` and Base USDC. One, e11, uses Solana. Two lines are over 8190 (e06 at 9820, e19 at 8212). Three header blocks are over 8190 (e06 at 14480, e19 at 10193, e26 at 8647). Seven tag counts are over 5. Nine of the 30 name `PAYMENT-RESPONSE` on the 402. Twenty name neither payment header. e06 names `PAYMENT-REQUIRED` and omits `PAYMENT-RESPONSE`.

Selected defect rows:

| Id | Line | Value | Header block | Tags | Body SHA-256 | URL |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| e06 | 9820 | 9800 | 14480 | 5 | `13bd8edad5558d9b97daeb1b8c9444e8bb7e77eba4695bfa0411f827b6df76b2` | `https://agent402.tools/api/tx-receipt` |
| e19 | 8212 | 8192 | 10193 | 5 | `bd8deae5f143ee71a638dc44b4c7b8145062bc862788bfd9c59316f733163601` | `https://x402.asterpay.io/v1/agent/deep-analysis/:address` |
| e26 | 8072 | 8052 | 8647 | 5 | `101abbc894b8d73d61618df5f63ff7c2733669096c400396b26810efebc21f4e` | `https://x402-seller-pmlm.onrender.com/price` |
| e09 | 3768 | 3748 | 4161 | 11 | `ef871be470ba58c299ce7438e889eae1c88222c6576f3de0e739ed4ddb3208e8` | `https://402.com.tr/api/x402/base-receipt` |
| e23 | 3596 | 3576 | 4150 | 10 | `c5596d3300d3ec85f0e5456bd6cc9b14465f000c143cdd2dc1471554e0a8668c` | `https://kronossignals.com/api/v1/funding-extremes` |
| e22 | 4948 | 4928 | 5178 | 9 | `f5da3d8f44f42b0a8590ebefa237c078dc3f56a1a19b25e0eb59895e9dfe65f9` | `https://edgar.apitoll.cloud/v1/edgar/filings` |
| e21 | 7012 | 6992 | 7242 | 8 | `15f0d15a9f0b4b956bfd2e115fac9919bc4df56dc9f8cff6b37e4d922e899115` | `https://gas.apitoll.cloud/v1/base/gas` |
| e24 | 5088 | 5068 | 5296 | 8 | `c74c10c973e9f47c64c81ce12a6a94a73f17da542d67d9836c682a0bdaa5b9f2` | `https://api.hyperextend.xyz/v1/candles/BTC/1m/latest` |
| e20 | 6488 | 6468 | 6756 | 7 | `d7f3e1e9b479eaca7219f86b01f675263e6acc5291b7a224fd0f834f89bfb185` | `https://headers.use.x402atlas.com/` |
| e13 | 5952 | 5932 | 6443 | 6 | `4184cf298253176e78ee5c96936af3e85c8d5730a567e8ad6fe892ffd568e95c` | `https://api.bitrefill.com/x402/gift-cards/search` |
| e11 | 1260 | 1240 | 2243 | 5 | `6091c1bc83617fcfaf79f35ba25caad78b52176f636e1dd9623bbfeca269f1ff` | `https://glim.sh/api/v1/twitter/tweets/search` |
| e02 | 3688 | 3668 | 3796 | 5 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | `https://search.agent.s.brave.app/res/v1/web/search?q=rust` |

e02 and e01 share the empty-body digest. e19's `resource.url` equals the literal path, including the colon segment. e06's 402 body says the call shape is POST. The GET still returned a v2 challenge, so the row stays. e47 and e48 are the same Agent402 card at two well-known paths (2017 bytes, 5 skills, protocolVersion `0.3.0`). e49 and e50 are the same Clash of Coins card (15120 bytes, 10 skills, protocolVersion `0.2.6`).

CORS notes that are easy to re-check:

- e11 OPTIONS allows `Authorization` and does not allow `payment-signature`. The 402 itself does expose the payment headers.
- e02 OPTIONS is 405 `Allow: GET, HEAD`. The 402 expose list is absent.
- e06 OPTIONS 204 lists `PAYMENT-RESPONSE`. The 402 expose list does not. The 402 list is the one that governs a browser read.
- e10, e05, e12, and e30 expose the payment headers on the 402 and allow `payment-signature` on OPTIONS.
- e26 OPTIONS `Access-Control-Allow-Headers` is `*`.

Probe volume behind the 50: 47 document and index GETs, 141 candidate GETs, 47 OPTIONS, and 14 extra `auth.md` GETs. The 50 are the ones that met the live rules. HTTP 404 catalog URLs, HTTP 403 challenge pages, and incomplete event streams are not in the file.

## Axis 4. What produced Tier 1 bugs, and three upgrades for v1.1

| Query | Probes or posts | Tier 1 outcome |
| --- | ---: | --- |
| CDP Bazaar resource URLs, newest pages plus a few search hits | 62 GETs | 47 HTTP 402 with a decoded payment header |
| Official MCP Registry `updated_since=2026-12-01` plus an `x402` name search | 35 GETs | 29 live MCP answers |
| Sibling `/.well-known/agent-card.json` and `agent.json` | 24 GETs on 12 hosts | 4 HTTP 200 cards on 2 hosts |
| Sibling and named `/auth.md` | 12 plus 14 GETs | 0 documents |
| X full archive, x402 plus receipt words, since 2026-11-20 | 19 posts | 0 endpoints. The vet402 link expanded to a photo |
| X full archive, distribution words, since 2026-12-01 | 10 posts | 1 non-social URL, then HTTP 405 on `developers.quip.network/mcp` |
| Official spec, blog, and registry docs | 47 GETs | 40 HTTP 200 |

The highest ratio of actionable bugs came from taking URLs out of the Bazaar catalog and the MCP registry and measuring the three header sizes. That is where the oversize lines, the tag counts, and the CORS splits came from. X keyword search produced volume and one usable expanded URL. Fuzzy `skills.sh` search produced install numbers that include rows whose ids do not contain `x402`.

Three upgrades to fold into x-twitter-agentic-research v1.1:

1. Start from `GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources` and `GET https://registry.modelcontextprotocol.io/v0.1/servers?updated_since=...&version=latest`. In this run those two patterns returned 47 of 62 payable 402s and 29 of 35 live MCP remotes. The X receipt query returned 19 posts and 0 Tier 1 endpoints.
2. Expand every `t.co` through `entities.expanded_url` or one redirect hop, then drop photo, `pic.x.com`, and status links before a number can enter a card. The vet402 link resolved to a photo, so "858 of 16655" stays Tier 3.
3. On every 402, store the raw line with CRLF, the value bytes, and the full header block as three fields. Flag a reconstructed line or value over 8190, a header block over 8190, `resource.tags` over 5, and an expose list that omits `PAYMENT-REQUIRED` or `PAYMENT-RESPONSE`. Drop `DEPLOYMENT_DISABLED` before a unit is written. Add one sibling GET of `/.well-known/agent-card.json` per new host. Do not spend the probe budget on `/auth.md` until one returns a document. Pin the foundation spec hash when reading receipt fields, because the Coinbase raw copy of the same path has no `errorMessage`.

## Lane index

Lane A (9): A1 receipt profiles, A2 Brave 402, A3 header budget, A4 tag cap, A5 CORS read and send, A6 Solana challenge, A7 spec drift, A8 distribution indexes, A9 the three v1.1 upgrades. Tiers: A1 and A7 are Tier 2. The other seven are Tier 1.

Lane B (5): B1 settled-then-error lab (Tier 3 counts, sandbox only), B2 MPP receipt fixture (Tier 2, no live receipt), B3 agent-card crawler (Tier 1 yield, 2 of 12 hosts), B4 catalog URL drift (Tier 1, glim 404 beside a 402), B5 Stripe PaymentIntent labeler (Tier 2, no PaymentIntent created).

Full text, the next build, and the 72 hour metric for each card are in `cards.json`.
