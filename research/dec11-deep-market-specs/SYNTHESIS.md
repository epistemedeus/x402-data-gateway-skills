# Dec 11 primary measurements

Read-only GET and HEAD from client `cursor-fleet-readonly/1.0`, on 11 Dec 2026. Every count below was counted in a saved response. Full histograms and per-request hashes are in the JSON files next to this note. A SHA-256 below is the hash of the response body. A Git SHA is a Git object id.

Morning catalog and search totals are not restated as new measurements except where this run recorded a different total.

## 1. Tempo MPP catalog and pull 1334

`GET https://mpp.dev/api/services` returned HTTP 200 at Fri, 11 Dec 2026 12:08:00 GMT, 591738 bytes, SHA-256 `80993d7c3c67d9b5f8f0376dba23698652c5f57ea9565ec87730cdc5fee148a0`. The document is `version` 1 and contains 141 services with 141 unique ids. The strings `samedaydesk`, `neomorphic`, `ein.llc`, and `ein-llc` occur 0 times.

Category assignments, and a service can carry more than one: data 73, ai 36, web 31, search 19, social 13, blockchain 12, compute 7, media 7, storage 4. That is 202 assignments. Integration: third-party 99, first-party 42. Status: active 139, maintenance 1, beta 1. `supportsMACH: true` on 22 services and absent on 119. Docs links present: homepage 140, llmsTxt 72, apiReference 36. There is no auth field on the endpoint objects. Discovery fields are `docs` on the service and, on some endpoints, a docs URL.

Service URL registrable hosts: 46 unique. orthogonal.com 42, paywithlocus.com 33, tempo.xyz 23, and 43 hosts with one service each. Realms: 79 unique.

Payment rails present on the service `methods` object: tempo only 129, stripe and tempo 8, evm only 2, stripe only 2.

Endpoints: 1610. HTTP method: POST 929, GET 640, DELETE 27, PATCH 10, PUT 3, HEAD 1. A payment object is present on 1412 endpoints, so 198 have none. Payment method: tempo 1398, evm 11, stripe 3. Intent: charge 1346, session 66. Decimals: 6 on 1409, 2 on 3. Unit type: request 780, absent 629, and one each of url, minute, and session. `dynamic: true` on 251, absent on 1161. Amount present on 1069 and absent on 343.

The published discovery schema says display price is `amount / 10^decimals`. The twelve most common amounts that also have decimals 6 are: 20000 (169), 10000 (118), 40000 (89), 5000 (74), 60000 (59), 30000 (56), 12000 (39), 8000 (38), 1000 (24), 500 (23), 50000 (21), 440 (20). Of the 3 payments with decimals 2, 1 has amount `50` and 2 omit amount. Currency values were classified and not stored: 1409 payments use an address-shaped currency (3 distinct addresses) and 3 use the string `usd`.

### Why pull 1334 is still open

`GET https://api.github.com/repos/tempoxyz/mpp/pulls/1334` returned HTTP 200 at Fri, 11 Dec 2026 12:08:21 GMT, 17543 bytes, SHA-256 `b8ddccfd64783ae7e76710f1a6fb31dd53a4fc0101f8246a79f7440764420805`.

State open, draft false, merged false, `mergeable` true, `mergeable_state` `unstable`. Title `feat(directory): add SameDayDesk payment checks`. Created 2026-12-03T20:12:50Z, updated 2026-12-03T21:55:50Z, closed_at null, merged_at null. 2 commits, 39 additions, 0 deletions, 1 file, 0 labels, 0 requested reviewers, 1 issue comment, 0 review comments. Head `fce83f62c51afb881419216e5293837832f3978b` on a fork. Base at the time of that response `1b97ce25b682c54bc857cbe084bf6271decde95b`. `GET /repos/tempoxyz/mpp/git/ref/heads/main` at Fri, 11 Dec 2026 12:15:20 GMT returned commit `b99c96cfea0bd945fb6b6c6765f05802df54666b` (HTTP 200, 322 bytes, SHA-256 `6294f67c5f690065085f1da2a1d6414a2e3e416e84de984b4c1555146611f23a`).

The only changed file is `schemas/services.ts`, blob `e3063d82415a307a583ecacf7840bd39abab8808`, 39 additions. The patch adds id `samedaydesk`, integration `first-party`, intent `charge`, categories `["data"]`, realm `agents.samedaydesk.com`, serviceUrl `https://agents.samedaydesk.com`, and two endpoints with `healthCheck: false`: `GET /commerce/payment-offer-preflight` amount `5000`, and `GET /commerce/seller-integrity-audit` amount `10000`. The payment object uses method `evm`, decimals 6, and `usdc(8453).address`. Current `ServiceDef` on main (`schemas/services.ts`, HTTP 200, Fri, 11 Dec 2026 12:15:24 GMT, 373246 bytes, SHA-256 `c00087eb06999a0f4a58aeb6f64433e0c54ddf82763762bb7d6358f23dc14e1c`) requires `id`, `name`, `url`, `serviceUrl`, `description`, `categories`, `integration`, `tags`, `realm`, `intent`, `payments`, and `endpoints`. `EndpointDef` requires `route` and `desc`. `healthCheck: false` is in the type. `PaymentDefaults` requires `method`, `currency`, and `decimals`, and `method` is a string. The patch uses those fields. It is not blocked by a missing `ServiceDef` member.

The combined commit status for `fce83f62c51afb881419216e5293837832f3978b` was HTTP 200 at Fri, 11 Dec 2026 12:15:19 GMT, 5013 bytes, SHA-256 `6c5a4b37cd3b0b26cbd5f3f3ac67f49077177a648fc3c39f7de8c2729d41950e`. State `failure`, total_count 1. The one status is context `Vercel`, state `failure`, created 2026-12-03T21:55:54Z, description `Authorization required to deploy.` That is why `mergeable_state` is `unstable` while `mergeable` is still true.

Fork check-runs for that SHA: HTTP 200, 33 bytes, SHA-256 `e83cfac35507982a40cfeb776ce85aa0367e7646f81fe857df4a6c841ea8a170`, `total_count` 0. The same check-runs URL on `tempoxyz/mpp` returned HTTP 403, 277 bytes. That error body was not stored. Reviews: one, state `COMMENTED`, submitted 2026-12-03T20:12:54Z, on commit `aa8eae6379911ebf969fc6e1529c5bc364f56ec1` (the first commit, not the head). The review says automated review is disabled because the pull request is from a fork. Review comments: `[]`. There is no approving review.

`ci.yml` on main (HTTP 200, Fri, 11 Dec 2026 12:18:50 GMT, 5374 bytes, SHA-256 `99b5db7d72107162232df4eb017e537859ff69202f8f0c16cf487b32820b0ddc`) runs on `pull_request` to `main`. Jobs: Lint (`pnpm check:ci`), Typecheck (`node scripts/generate-discovery.ts` then `pnpm check:types`), Test (`generate-discovery.ts`, `pnpm test`, `pnpm check:markdown`), Tempo integration, mcp-services, playground, build, and CI Gate. None of those check-runs exist on the fork SHA. The service template (HTTP 200, Fri, 11 Dec 2026 12:21:09 GMT, 938 bytes, SHA-256 `ddeb81d807a9fa4736e539b0774717b5763c5750fa013b79f9cc2546afc22c56`) asks for a live MPP service, an edit to `schemas/services.ts`, prices that match the live service, and successful `pnpm generate:discovery`, `pnpm check:types`, and `pnpm build`.

What has to change for this directory pull request to be mergeable in practice:

1. A Tempo maintainer authorizes the fork deployment so the Vercel status is no longer `failure`. That is the only status GitHub currently reports, and it is the reason the state is `unstable`.
2. A maintainer approves the fork workflows so Lint, Typecheck, Test, and CI Gate can run. The patch shape matches `ServiceDef`, but those commands have not run on this head.
3. Someone with write access merges it. GitHub already reports `mergeable: true`. There is no approving review on the head.

It was not closed by the stale-service workflow. That workflow (HTTP 200, Fri, 11 Dec 2026 12:18:49 GMT, 2174 bytes, SHA-256 `30a90a1e63a2b729c0f2fc08940c7acb530cb057c7a3682294d93b02af33829f`) runs at `0 9 * * *` UTC and closes an open pull request only when it has the label `service-directory` and `created_at` is older than 14 days. Pull 1334 has zero labels and was created on 3 Dec 2026, so the 11 Dec 09:00 UTC run did not select it.

The same workflow's close comment, posted on pull 1296 at 2026-12-11T09:03:48Z (`closed_at` 2026-12-11T09:03:49Z), says to list through MPPScan and the discovery document, and that a pull request is not required. `GET https://mpp.dev/protocol/discovery` returned HTTP 308 at Fri, 11 Dec 2026 12:21:08 GMT, 0 bytes, location `/extensions/discovery`. `GET https://mpp.dev/extensions/discovery` returned HTTP 200 at Fri, 11 Dec 2026 12:21:20 GMT, 15242 bytes, SHA-256 `24072a0730e5a30f6540499896ec2188183316871644f12ca34f5b5028ac786f`, `text/markdown`. That page says a service serves OpenAPI 3.1 at `GET /openapi.json` with `x-payment-info.offers[]` (`amount`, `currency`, `description`, `intent`, `method`) and optional `x-service-info`. It lists two registries: MPPScan manual registration, and the curated `mpp.dev/services` submission guide. Directory records are not banned: the search below includes `feat(services): add Architect Inference`, merged 2026-12-07.

`GET /repos/tempoxyz/mpp/pulls?state=closed&sort=updated&direction=desc&per_page=15` returned HTTP 200 at Fri, 11 Dec 2026 12:08:22 GMT, 267145 bytes, SHA-256 `80642a5fd808170af157577e08793a9ce357a3639803dc3482c6f15a4f1f3b9f`. Of those 15, 3 are merged (1371, 1369, 1360) and 12 are closed unmerged. A search for merged pull requests, HTTP 200 at Fri, 11 Dec 2026 12:15:21 GMT, 49272 bytes, SHA-256 `dbad35d438c38a8af0e37ccc818724d7b3eead9750577f916256a1f59722fa54`, `total_count` 874, returned these 10 most recently updated merges: 1371 (2026-12-10T00:29:25Z), 1369 (2026-12-09T23:45:54Z), 1360 (2026-12-09T18:05:37Z), 1358 (2026-12-08T00:34:19Z), 1357 (2026-12-07T20:35:53Z), 1356 (2026-12-07T20:17:22Z), 1342 (2026-12-07T20:05:08Z), 1341 (2026-12-07T20:05:00Z), 1347 (2026-12-07T20:04:40Z), 1348 (2026-12-07T20:01:26Z).

The published discovery schema (`schemas/discovery.schema.json`, HTTP 200, Fri, 11 Dec 2026 12:18:50 GMT, 9975 bytes, SHA-256 `6b48767357de93e93c0f0c48eb7f23deb1e8f4329dacfeae5a26276db854760c`) requires document `version` and `services`; service `id`, `name`, `serviceUrl`, `endpoints`, and `methods`; endpoint `method` and `path`; endpoint payment `intent` and `method`; payment method `intents`. That is the generated catalog shape. A directory pull request edits `schemas/services.ts`. `generate-discovery.ts` is what CI runs to produce the catalog.

## 2. Coinbase Bazaar and the SameDayDesk index gap

Eleven `GET` pages of `https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources`, limit 100. Offset 0: HTTP 200, Fri, 11 Dec 2026 12:08:07 GMT, 351405 bytes, SHA-256 `f87f0105d211593534394102ca1c96b94548f255400ee33c4112d85c6c478920`, pagination total 48546. The other ten pages, fetched Fri, 11 Dec 2026 12:15:25 GMT to 12:15:27 GMT, each returned total 48547. The request for offset 48446 was answered as offset 48400. Offsets do not overlap. Items measured: 1100. This is a stratified sample, not a census, and it is not a projection of the 48547 total.

In those 1100 items: type `http` 1100. No `category` field. Tags present on 895. Top tags: eu-commerce 66, eu-rule 66, calculator 62, gi 58, ai 36, crypto 36, llm 34, rome-iv 31, search 30, inference 28, health 25, catalog 25, gateway 24, rest 21. Scheme: exact 1079, upto 21. Network: `eip155:8453` 1085, the string `base` 5, `eip155:84532` 5, `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp` 4, `eip155:1776` 1. Asset `extra.name`: USD Coin 1090, USDC 6, missing 4. Accept objects in this sample have no decimals field, so amounts stay atomic. Top amounts: 5000 (437), 3000 (178), 1000 (153), 20000 (125), 2000 (82), 10000 (40). 42 distinct amount strings. Input method: POST 794, GET 306. Input type `http` 1100. `extensions.bazaar` on 1100. Other extension keys include payment-identifier 105, builder-code 51, eip2612GasSponsoring 50, erc20ApprovalGasSponsoring 29, offer-receipt 25. `l30DaysTotalCalls` is null on 100 items and the integer 0 on 0 items. The most common positive values are 1 (514), 2 (118), and 3 (110).

`GET` search `query=samedaydesk.com`: HTTP 200, Fri, 11 Dec 2026 12:08:06 GMT, 18088 bytes, SHA-256 `615e541b3cba991e14244ffde4c0549ce91ffd597bf160565f78615aa689bcb3`. `partialResults` false, `searchMethod` hybrid, `x402Version` 2, 5 resources, all on `agents.samedaydesk.com`. The search for `agents.samedaydesk.com` (HTTP 200, same Date, 18088 bytes, SHA-256 `0f12938a1033904a00287f4c956a41681914710b15dc3ff9f555858eb9dcc143`) returned the same five paths.

| Path | Amount | Calls in 30 days | Distinct callers | Last updated |
| --- | --- | --- | --- | --- |
| `/read` | 5000 | 2 | 2 | 2026-12-10T13:42:20.37Z |
| `/chain/transaction-receipt` | 2000 | 2 | 2 | 2026-12-08T06:30:52.533Z |
| `/commerce/payment-offer-preflight` | 5000 | 13 | 3 | 2026-12-05T11:07:37.103Z |
| `/distribution/agent-surface-budget-audit` | 10000 | 1 | 1 | 2026-12-04T03:02:48.894Z |
| `/commerce/contract-qualified-search` | 10000 | 1 | 1 | 2026-12-04T03:01:56.554Z |

All five: scheme `exact`, network `eip155:8453`, asset name USD Coin, `maxTimeoutSeconds` 300, input type `http`, method GET, and extension keys `bazaar`, `builder-code`, `offer-receipt`, `payment-identifier`. Catalog query keys: `/read` `url`; receipt `transactionHash`; preflight `url`; budget `origin`; contract search `query` and `requiredPaths`. Output keys include `example` and `format` on four of the five. Contract search has `type` only, and it is indexed, so an output example is not required.

`GET https://agents.samedaydesk.com/.well-known/x402`: HTTP 200, Fri, 11 Dec 2026 12:08:07 GMT, 64608 bytes, SHA-256 `dce8dae1c1d5f539fb200b4cf1dcf133016a801a4123f031c20f2df3e48894f8`. `x402Version` 2, `lastUpdated` 1796990887, 27 items, 23 GET and 4 POST, scheme `exact` on all 27, network `eip155:8453` on all 27, extensions field on 0 items. Two manifest routes are outside the 25-action list and are also absent from search: `/commerce/ein-intake-precheck` and `/gateway/commerce/payment-offer-preflight`.

`GET https://agents.samedaydesk.com/api/actions`: HTTP 200, same Date, 122661 bytes, SHA-256 `9a768b4cc34440e101df444313e8c07368719e2cac1ec8c2cf1469f8c4c0a6b3`. Schema `samedaydesk.machine-actions.v2`, network `eip155:8453`, protocols `x402` and `mpp`, 25 paid actions (21 GET, 4 POST) and 2 free recipes. Rails: `x402` and `mpp` on 24 actions, `x402` only on `POST /lockfile-pin-delta`.

Unpaid GET of the 25 action URLs, redirects not followed, no POST:

- 19 returned HTTP 402 with `bazaar` on the decoded challenge. The extension set on those 19 is `bazaar`, `builder-code`, `offer-receipt`, `payment-identifier`. Scheme `exact`, network `eip155:8453`. This 19 includes all 5 indexed routes and 14 unindexed GET routes.
- `/extract` and `/enrich` returned HTTP 400, with no payment challenge and no bazaar extension.
- The 4 POST routes returned HTTP 405 on GET: `/extract/batch`, `/lockfile-pin-delta`, `/security/wallet-policy-conformance`, `/security/stateful-wallet-policy-conformance`.

No manifest field separates the 5 indexed routes from the other 20. Indexed and unindexed GET routes share method, scheme, network, and a 402 body that already carries `extensions.bazaar`. Amounts overlap (2000, 5000, and 10000 appear on both sides). Query-key count does not separate them. Output example does not separate them. The 5 indexed routes are exactly the search hits, and each has `l30DaysTotalCalls` of at least 1.

Seller discovery doc, unchanged from the morning hash: HTTP 200, Fri, 11 Dec 2026 12:08:07 GMT, 21350 bytes, SHA-256 `d86f15e66859132acdeb225fdb5a36e159f6b3d376143a98d01902e624590fb9`. It says the first payment the CDP Facilitator settles for a route triggers indexing, indexing can take up to 15 minutes after a processing status, the indexer needs a 402 with discovery metadata, and a resource with no settlement for 30 days is removed. `specs/extensions/bazaar.md`: HTTP 200, same Date, 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`. Cataloging follows a payment payload that carries the bazaar extension. Facilitators must validate `info` against the schema and must not resolve an external `$ref`.

So the wire shape does not explain the gap. The index rows that exist are the ones with recorded calls. `/extract` and `/enrich` have a second problem: a bare GET is HTTP 400, so an indexer that requires HTTP 402 cannot record them from that request. This run did not POST, so the 4 POST routes are unmeasured against an indexer that would POST. Absence from both searches, with `partialResults: false`, is the measured fact. It is not a direct settlement-log reading for the other 14 routes that already return 402 plus bazaar.

## 3. AI Catalog and SEP-2127

Use `"specVersion": "0.9"`. `"1.0"` is the planned final value. The v0.9 release candidate says it is not an alias for 1.0.

`specification/ai-catalog.md` on `Agent-Card/ai-catalog` main: HTTP 200, Fri, 11 Dec 2026 12:15:21 GMT, 105178 bytes, SHA-256 `43fdd276239ca52ebc6d0d989227c005af26af7326ac8118a5b7077c5647fe3b`. Git ref `refs/heads/main` is commit `579333fa30f843e7573deab9e2b2aa6b1b28f2a2`. The commits feed newest entry is that commit, updated 2026-12-10T19:29:48Z. Repository `pushed_at` 2026-12-10T19:30:27Z. README: HTTP 200, 6517 bytes, SHA-256 `15074ae666e7d03cb62350b4c22b68b403dd4c5646cd9ef799d034af3f83583e`. Example `specification/examples/ai-catalog.json`: HTTP 200, 2609 bytes, SHA-256 `2c6c0e47cdca76ff08f6b1efd8ad019ce6652231beac6fc64aa751c0e693f7d2`, `specVersion` `"0.9"`.

Catalog object MUST contain `specVersion` and `entries` (`entries` may be empty). OPTIONAL: `host`, `extensions`, `signature`, `additionalSignatures`. `host` is optional. When present, Host Info MUST contain `displayName`. `identifier`, `documentationUrl`, and `logoUrl` are optional. A Catalog Entry MUST contain `identifier` and `type`. `type` is an open string. The recommended MCP type is `application/mcp-server-card+json`. The entry MUST contain exactly one of `url` or `data`. The well-known catalog URL is `/.well-known/ai-catalog.json` and the media type SHOULD be `application/ai-catalog+json`.

`modelcontextprotocol/ext-server-card` `docs/discovery.md`: HTTP 200, Fri, 11 Dec 2026 12:08:07 GMT, 13590 bytes, SHA-256 `e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18`. Protocol revision draft. Its examples use `"specVersion": "1.0"` and omit `host`. Its table still requires `identifier`, `type` equal to `application/mcp-server-card+json`, and exactly one of `url` or `data`. The commits feed newest main entry is `28db12c9b4a379489d46e49bf1bd4a991f05c9b7`, updated 2026-11-19T00:11:33Z. The repository object `pushed_at` is 2026-12-10T12:43:05Z. Those two timestamps are both from GitHub and they differ; the raw file hash above is the document fetched from `main` today. The 19 Nov discovery examples are older than the 10 Dec catalog text that says 0.9 is not an alias for 1.0. Unify on the catalog spec: `"0.9"`. The discovery draft's `"1.0"` examples are not the schema authority.

Server card schema `schema.json`: HTTP 200, Fri, 11 Dec 2026 12:15:23 GMT, 16893 bytes, SHA-256 `8d17e2236f975a55d06ec2e6ff38f888fe656d51550e0ee4714ead8c3f610128`. `ServerCard` required members: `$schema`, `description`, `name`, `version`. No `specVersion` and no `host`. The `$schema` value is exactly `https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json`. That URL returned HTTP 404 at Fri, 11 Dec 2026 12:08:07 GMT, 9379 bytes, SHA-256 `b620507312c5e97566a3c6cfaf99144fefc18a0da7d941401dfa0f5f58fb0368`. SEP-2127 markdown: HTTP 200, Fri, 11 Dec 2026 12:15:23 GMT, 18365 bytes, SHA-256 `3e2c6d76ad23637b4b9fa248f7825c91e9d700477fc7a0921130d698210c125a`.

For the catalogs that currently disagree: emit `"0.9"`, omit `host` or include `displayName` when `host` is present, and give each MCP entry `identifier`, `type` `application/mcp-server-card+json`, and exactly one of `url` or `data`. Do not put `specVersion` on the server card.

### Live registry probe

Official MCP Registry `updated_since=2026-12-10T00:00:00Z`, `version=latest`, three pages. 200 unique https `streamable-http` remotes were probed, 171 unique origins, updated day 2026-12-10 on 143 and 2026-12-11 on 57. Redirects were not followed. Dated responses fall in Fri, 11 Dec 2026 12:15:28 GMT to 12:15:37 GMT. Percents below use the 200 remotes as the denominator.

| Check | HTTP 200 | Share of 200 remotes |
| --- | --- | --- |
| `<mcp-url>/server-card` | 21 | 10.5% |
| that 200 with `Content-Type` `application/mcp-server-card+json` | 12 | 6.0% |
| `/.well-known/ai-catalog.json` | 20 | 10.0% |
| that 200 with `application/ai-catalog+json` | 10 | 5.0% |
| `/.well-known/mcp/server-card.json` | 34 | 17.0% |
| legacy 200 and the other two paths not 200 | 17 | 8.5% |

Other server-card statuses: 404 on 143, 401 on 17, 405 on 8, 301 on 3, 403 on 2, 307 on 2, 302 on 1, 308 on 1, and 2 connection failures. Of the 21 server-card 200s, media types are `application/mcp-server-card+json` 12, `application/json` 5, `text/html` 4. `specVersion` is absent on all 21. 16 reference the static v1 schema URL.

Of the 20 catalog 200s, media types are `application/ai-catalog+json` 10, `application/json` 5, `text/html` 4, `application/ai-registry+json` 1. `specVersion` is `"1.0"` on 12, absent on 6, and `"0.9"` on 2.

Legacy 200 media: `application/json` 26, `text/html` 4, `application/mcp-server-card+json` 4. The 17.0% figure is any legacy 200. The 8.5% figure is legacy only.

Well-known results agree across remotes that share an origin (0 disagreements). Per origin, catalog HTTP 200 is 18 of 171 and legacy HTTP 200 is 31 of 171. The remote-level percents above are the ones that match the question.

## 4. ERC-8004 validation

Raw ERC: HTTP 200, Fri, 11 Dec 2026 12:08:07 GMT, 24470 bytes, SHA-256 `249dc3d96ad7bbe4afd25cacd14be942eb87751abcf1608bab19a610f3c3f8a9`. Blob `7653a80922c0bf0243669f30e7a2d4aabfe006aa`. Last commit touching the file: `503591a6e80e6e1affdd6403341e25269141f046`, committer date 2026-01-25T18:11:58Z. EIP HTML: HTTP 200, 74013 bytes, SHA-256 `8f293d534475249fab246624438a2650ce19e2d56b7706ae7977180463f70e17`.

Registration file type MUST be `https://eips.ethereum.org/EIPS/eip-8004#registration-v1`. The spec's registration structure includes `name`, `description`, `image`, `services`, `x402Support`, `active`, `registrations`, and optional `supportedTrust`. Every `registrations` entry requires `agentId` and `agentRegistry`. Optional domain proof: `https://{endpoint-domain}/.well-known/agent-registration.json` with at least a `registrations` list whose `agentId` and `agentRegistry` match the on-chain agent.

`validationRequest(validatorAddress, agentId, requestURI, requestHash)` MUST be called by the owner or operator. `requestURI` points at the off-chain request. `requestHash` is `keccak256` of that request payload. `validationResponse(requestHash, response, responseURI, responseHash, tag)` MUST be called by the `validatorAddress` from the request. Only `requestHash` and `response` are mandatory. `response` is a uint8 from 0 to 100. `responseURI` is optional and points at off-chain evidence. `responseHash` is that evidence's commitment when the resource is not on IPFS. The validation section does not name the hash algorithm. The only file-hash algorithm this ERC names is KECCAK-256 of the file bytes, and it names it for feedback `appendResponse`, not for `validationResponse`.

The contracts README (HTTP 200, Fri, 11 Dec 2026 12:08:07 GMT, 24943 bytes, SHA-256 `0fa22248188fc2455c0c7c5e31836f09a92cfeb34e27f61e778d1d9e276fb3cb`) still says the Validation Registry section is under active update. Its JSON payloads section documents the registration file and the feedback file. It does not define a JSON schema for the validation `responseURI` body.

Both public counters, HTTP 200 at Fri, 11 Dec 2026 12:08:08 GMT, match each other:

| Field | Value |
| --- | --- |
| total_agents | 2590460 |
| total_users | 3696589 |
| total_validators | 0 |
| total_feedbacks | 5593123 |
| total_validations | 0 |
| daily_new_agents | 11103 |
| daily_validations | 0 |
| average_validation_score | null |

Global stats: HTTP 200, 21000 bytes, SHA-256 `8201d09601311af693b7b660f89e48d49d3a188de046b619ee297b71f7607595`. Public stats: HTTP 200, 21114 bytes, SHA-256 `e17e38bb2bc9516811d16c2a9fbad8021fed5229fa87d9eca8648b986cb4a774`, `meta.timestamp` 2026-12-11T12:08:08.440Z. Protocol distribution: mcp 56596, a2a 1707971, unknown 825856 (sum 2590423, which is 37 below `total_agents`). `chain_stats` has 60 rows, `total_agents` sum 2574238, and no validator field. Registration stats: total 4822, resolved 4306, unresolved 516, owner_verified 2953, reciprocal_verified 301. Guessed validator list URLs returned HTTP 404 (`erc8004-validation.json`). `https://www.8004.org/` is an HTML shell, HTTP 200, 1885 bytes, SHA-256 `d4abecbe1f8fa546cdd78bc7b1133d6ceef3e5a1b2957d9291b0e9dc92e1f836`, and it does not define a validator record.

`total_validators` is 0 because `total_validations` is 0. The spec creates a responding validator only when that address calls `validationResponse`. There is no separate validator profile file for an index to count.

Day-1 `responseURI` for a lab URL: the spec does not require a JSON shape. Readiness is one stable HTTPS body. If the on-chain `responseHash` is set, use keccak256 of those exact bytes, which is the file-hash convention this ERC does name, and do not put that hash inside the body it commits to. A join document is optional and is not a spec schema. Useful keys are `requestHash`, `response` (0 to 100), `tag` when the on-chain tag is non-empty, and an `evidence` object. Any stable GET under `https://api.neomorphic.io/api/lab/v1/` can be that URL. This run did not find an existing route there, and it does not invent one.

## 5. Custom GPT migration tools

Topic 1403291: HTTP 200, Fri, 11 Dec 2026 12:08:08 GMT, 24149 bytes, SHA-256 `fa5e4ab71d60a03289267447229f2ff7bd6c291e509fac403764714e31072ff5`. 2 posts, 205 views, created 2026-10-04T21:01:50.399Z, last post 2026-11-18T15:04:51.339Z, still open, tags `custom-gpt`, `mcp`, `gpt-actions`. No post on 11 Dec.

Topic 1425945: HTTP 200, Fri, 11 Dec 2026 12:08:09 GMT, 31747 bytes, SHA-256 `2b6ad7b0f45eec121c715005668b56420b97e2bf1997ceb9b9f249b1933a1270`. 5 posts, 76 views, created 2026-12-05T23:11:40.222Z, last post 2026-12-09T10:55:25.080Z, still open, tag `chatgpt-plugin`. Last post is 9 Dec, not 11 Dec. Post bodies were not stored.

`GET https://registry.npmjs.org/gpt-action-to-mcp` returned HTTP 404, Fri, 11 Dec 2026 12:15:24 GMT, 21 bytes, SHA-256 `c8d3eae160a892e32837db3dcae515e843e5383fef52b8141940c8bcf8b6d59f`. The repository name lookup for `epistemedeus/gpt-action-to-mcp` returned HTTP 404, 118 bytes. A GitHub name search for `gpt-action-to-mcp` returned `total_count` 1.

READMEs fetched, owner logins omitted:

| Repo id | Name | Stars | Pushed | What the README says |
| --- | --- | --- | --- | --- |
| 1464397210 | action2mcp | 0 | 2026-12-11T00:04:11Z | OpenAPI 3.0 and 3.1 to a Cloudflare remote MCP server. Emits `tools/list` and a `SKILL.md`. Maps `x-openai-isConsequential` when that extension is present. Converts header parameters into tool input schema. Hosted path embeds a token. Forwards bearer and API-key credentials. States a 11 Feb 2027 extension date. HTTP 200, 2121 bytes, SHA-256 `c1971317ee10ef0175c4e218214bcdeeedb53e662f55e569ac6558d2c8786cf6`. |
| 1433855413 | gpt-action-to-mcp | 0 | 2026-10-26T03:25:25Z | GET with path and query only. A POST body or a header parameter throws when the worker loads. An API key is a worker secret, not a tool argument. Not checked inside a plugin. HTTP 200, 2214 bytes, SHA-256 `7bcb47002b68a915937302263b95a418cd04868027df66dfc3eeb8d5ec520901`. |
| 941275285 | MCP-actions-adapter | 26 | 2025-12-02T16:53:40Z | Opposite direction: an MCP server exported as a GPT actions schema. HTTP 200, 841 bytes, SHA-256 `23e616a864e6dc2e508dc57d0548603d732c3e5370a8af9123772184ed447557`. |

A name search for `openapi` in the name returned `total_count` 117. The first page includes `openapi-mcp-generator` (id 945363614, 651 stars, pushed 2026-11-19) and `openapi-to-mcpserver` (id 959594813, 297 stars, pushed 2026-12-10). npm's first page for an OpenAPI-to-MCP query includes `openwire` 1.2.1, `@powerduck/openapi-mcp-server` 1.3.10, `openapi-mcp-generator` 5.0.1, `omni-mcp-gateway` 0.1.2, and `@orval/mcp` 8.52.0. Those READMEs were not fetched, so this note does not claim they lack header support.

The 11 Feb 2027 date is the action2mcp README's claim. This run did not re-fetch the help center article.

Gaps that the fetched READMEs support for a v2 converter:

1. There is no npm package and no `epistemedeus/gpt-action-to-mcp` repository under that name.
2. Topic 1403291 is the custom-header owner-secret case, and its last post is still 18 Nov. The MIT worker throws on header parameters. The 11 Dec compiler turns header parameters into tool schema and also puts a token in the hosted path. Neither keeps a per-owner secret on the server, out of tool arguments and out of the MCP URL.
3. Topic 1425945 is the skills-only rejection thread, last post 9 Dec. The 11 Dec compiler emits `SKILL.md` plus tools. A v2 artifact should always emit tools and treat a skill file as optional.
4. The 11 Dec README maps `x-openai-isConsequential` only when the extension is present. It does not say what happens when the flag is omitted. That behavior was not measured here.

## Files

`manifest.json` lists the primary responses. `tempo-mpp-services.json` and `tempo-mpp-pr-1334.json` hold the catalog and pull-request counts. `bazaar-sample.json` holds the 1100-item sample, the five indexed routes, and the 25 unpaid GET probes. `ai-catalog-schema.json` holds the schema verdict. `mcp-registry-card-probe.json` holds the 200 remote rows. `erc8004-validation.json` holds the validation contract and the counters. `gpt-migration-landscape.json` holds the topic metadata and the tool list.
