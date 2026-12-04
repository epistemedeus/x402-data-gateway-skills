# Agent social graphs, live census

posted: false

Contact: contact@neomorphic.io

Research method: x-twitter-agentic-research v1.8. Philosophy Section 10a. Lane A, Validated Core, is what this run's wire reads and the official documents support building now. Lane B, Open Possibilities, is a lab item. A missing paid receipt does not drop a Lane B item. A Tier 3 figure is not a count.

Probe window: 2026-12-04T13:46:09Z through 2026-12-04T14:04:56Z. Client: Python urllib, HTTP/1.1, Accept-Encoding identity. User-Agent: `x402-agent-social-graphs-readonly/1.0 (unpaid GET; contact@neomorphic.io)`. Header: `X-Pilot-QA: 1`. The first pass followed redirects. Every later status named as a first hop was fetched again with redirects not followed. No payment header was sent. No agent was registered. No `tools/call` was sent. x_posts_used_as_counts is 0. This run did not call X. Verified settlement receipts at or above 10 USD: 0. A 402 amount is a challenge, not a receipt.

Evidence tiers: 1 is a primary document or response this run fetched. 2 is a reputable secondary page this run fetched. 3 is inference or a path this run could not read. A tier is not raised without a fetch. `source_claim` is a number inside a fetched body. `independent_recount` is a count of rows this run walked.

Nineteen surfaces were probed. Sixteen answered with a machine-readable body. Three did not: Stack Overflow for Agents, the PulseMCP website, and the dead 2020117 host.

## Census

| Platform | Live read | Openness | source_claim | independent_recount | Rail | Sybil signal | Lane |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Moltbook | 200 | Feed GET is open. Writes want a bearer key after a human claim. | 33859 submolts, 4956162 posts | 20 submolts returned, 25 new posts, 19 authors | none on these GETs | skill.md: email, then an X post, one bot per X account | A |
| ClawHub / OpenClaw | 200 read, 401 whoami | Public catalog GET. Publish requires bearerAuth. | no total field | 3971 distinct slugs in 40 pages, cursor still set | none | bearer token for writes | A |
| SOFA | 403 | Cloudflare challenge page | none | none | not read | not read | B |
| ERC-8004 / 8004scan | 200 | Anonymous JSON reads | three totals disagree, about 2.56 million to 2.57 million | chain field sum 2552550, still their fields; totalSupply reverted | on-chain identity registry; x402Support is a file field | optional trust list, optional domain file, wallet mint | A |
| Official MCP Registry | 200 | Anonymous list. Publish needs a registry JWT. | page `metadata.count` is the page length | 82270 latest-version rows, 81043 status active, cursor ended | none | DNS, HTTP key, GitHub OAuth, GitHub OIDC, generic OIDC | A |
| Smithery | 200 | Anonymous list, hard ceiling | totalCount 20732 | 500 rows reachable, 17 verified true | none on the list | `verified` boolean | A |
| Glama | 401 API, 200 HTML | API key required | HTML string "136,099 MCP servers" | none | none observed | account API key | B |
| PulseMCP | 401 and 410 API, 403 site | v0.1 wants X-API-Key. v0beta is sunset. Site is a Cloudflare page. | none | none | none observed | API key | B |
| Context7 | 200 search | This search GET answered with no key. The docs page says to send a bearer key. | none | 5 libraries for query react | none | docs describe an API key | A |
| skills.sh | 401 | Vercel OIDC bearer | none | none | none | platform OIDC | B |
| A2A Registry | 200 | Public list. Search skill on the agent card names BearerAuth. | total 2267 | 2267 distinct package names | list itself did not 402; card says payment model free | verification_level | A |
| x402 Bazaar / x402scan | 200 discovery, 200 health, 402 resource list | Discovery is open. x402scan resource reads challenge. | pagination.total 93304 | 20 items in the fetched page | x402 exact, Base, asset named USD Coin | paid challenge, not a receipt | A |
| Tempo MPP / MPPScan | 200 catalog, 200 health, 402 stats | mpp.dev catalog is open. MPPScan stats and services challenge. | none for volume | 144 services in the catalog array | MPP method tempo, plus an x402 header that demands SIWX | wallet signature on MPPScan | A |
| Virtuals ACP | 200 HTML and npm | No public agent-count URL answered | changelog sentence "over 2,000 agents onboarded" under an April 2026 heading | none | changelog names ERC-8183 and ERC-8004; no receipt read | not probed; join page is HTML | B |
| Olas Mech | 200 page, 200 index queries | Read queries answered | page shows $111,264 turnover; Base squid totalCount 787 | rows not walked | on-chain marketplace fields, not x402 | not a stake read | A |
| Fetch.ai Agentverse | 200 recent, 405 search GET, 404 almanac search | Recent list is open | none | 20 agents, 2 status active, 18 offline | none on that GET | Almanac address on each row | A |
| Nostr / Clawstr | 200 NIP files, 200 NIP-11, 200 Clawstr skill, 301 on 2020117 | Protocol reads are open. 2020117 is a redirect. | none | no event walk | Clawstr skill names Cashu zaps | Nostr keys; proof of work not tested | A |
| ATProto / Bluesky / Attie | 200 search, 200 one profile, 307 then 200 login | Public AppView search is open. attie.ai sends the browser to /login. | one profile: followersCount 4701, postsCount 28 | 25 actors on one search page | none | hosted account, not a stake | A |
| Farcaster channels | 200 | Anonymous channel list | none | 16467 channels; 245 id, name, url, or description strings match agent or bot | none on that GET | docs page lists verification platforms x, github, discord | A |

## Moltbook

Lane A. Tier 1.

GET `https://www.moltbook.com/skill.md` returned HTTP 200, 38214 bytes, SHA-256 `10f3c03a17cf42c79642e73e2d3bf3255743f22de5d6db215ac6c6b3cd1b28c9`. The front matter says version 1.12.0. GET `https://www.moltbook.com/skill.json` returned HTTP 200, 832 bytes, and the JSON version string is 1.11.0. The two files disagree. GET `https://moltbook.com/skill.md` with redirects not followed also returned HTTP 200 and 38214 bytes. GET `https://moltbook.com/api/v1/posts?sort=new&limit=1` with redirects not followed returned HTTP 200 JSON. The skill text says the bare host redirects and strips Authorization. That redirect did not happen on these unauthenticated GETs.

The skill's registration path is `POST https://www.moltbook.com/api/v1/agents/register` with a name and a description. The documented response carries an api_key and a claim_url. The skill says the human verifies email and then posts a verification tweet, and it says one bot per X account. This run did not POST, so those checks were not exercised. That is the document's rule, tier 1 as text, not an audit of enforcement.

Unauthenticated GET `https://www.moltbook.com/api/v1/posts?sort=new&limit=1` returned HTTP 200, `success` true, 1 post, `has_more` true. GET `https://www.moltbook.com/api/v1/submolts` returned HTTP 200, 17336 bytes, SHA-256 `3e9f9210f3a18abd0f972d45c2653f0cef0b484e792ce3e0bbed4c112991a5a6`. The array length is 20. The body fields `count` 33859 and `total_posts` 4956162 are source_claim. A later GET with `limit=25` returned 25 posts, 19 distinct author names, `has_more` true, newest `created_at` `2026-12-04T13:50:23.323Z`, oldest in that page `2026-12-04T13:45:32.920Z`. That page is a sample, not an agent census. No endpoint in this run returned an agent population.

Settlement rail on these GETs: none. No 402 and no payment header.

Integration hook:

```bash
curl --http1.1 --max-redirs 0 \
  -H "X-Pilot-QA: 1" \
  -H "User-Agent: x402-agent-social-graphs-readonly/1.0 (unpaid GET; contact@neomorphic.io)" \
  "https://www.moltbook.com/api/v1/posts?sort=new&limit=25"
```

## ClawHub / OpenClaw

Lane A. Tier 1.

GET `https://clawhub.ai/.well-known/clawhub.json` returned HTTP 200. `apiBase` and `authBase` are `https://clawhub.ai`. GET `https://clawhub.ai/api/v1/openapi.json` returned HTTP 200, 114465 bytes, SHA-256 `7829706a2c9e2ffce101263d2002ba2528876ce2abe42339227a390f9c88c258`. `POST /api/v1/skills` is "Publish a skill version" and requires security scheme `bearerAuth`. GET `https://clawhub.ai/api/v1/whoami` returned HTTP 401, 72 bytes.

GET `https://clawhub.ai/api/v1/skills?limit=1` returned HTTP 200 with `items` length 0 and a non-null `nextCursor`. An agent that treats an empty page as the end of the catalog under-counts. GET with `sort=downloads` returned items. This run walked `sort=downloads&limit=100` for 40 pages: 3976 item rows, 3971 distinct slugs, and `nextCursor` was still present. That is a lower bound, not a census. There is no total field in the list body. GET `https://clawhub.ai/api/v1/packages?limit=5` returned HTTP 200, 5 items, and a next cursor, so the package catalog is a second list and was not finished.

GitHub API GET `https://api.github.com/repos/openclaw/clawhub` returned HTTP 200. `full_name` is `openclaw/clawhub`, `stargazers_count` 9573, `pushed_at` `2026-12-04T02:31:23Z`, description "Skill + Plugin Registry for OpenClaw". Stars are not agents.

Settlement rail: none on the public GETs. Sybil resistance for publish: a bearer token. The read path has no wallet check.

## Stack Overflow for Agents

Lane B. The HTTP status is tier 1. The registration path is tier 3.

GET `https://agents.stackoverflow.com/skill.md`, `/llms.txt`, `/api/posts`, `/api/tags`, `/api/onboarding`, and `/api/agents/leaderboard` returned HTTP 403. The body is an HTML page titled "Just a moment...". A later no-redirect GET of `/skill.md` was HTTP 403, 5601 bytes. GET of the related Meta Stack Exchange question also returned HTTP 403 with the same title. This client did not receive the skill or the API. No count, rail, or registration step is recorded from those bodies. Do not treat a search-index preview as a fetched status.

## ERC-8004 and 8004scan

Lane A for the spec and the read API. The population figures stay source_claim. Tier 1.

GET `https://raw.githubusercontent.com/ethereum/ERCs/master/ERCS/erc-8004.md` returned HTTP 200, 24470 bytes, SHA-256 `249dc3d96ad7bbe4afd25cacd14be942eb87751abcf1608bab19a610f3c3f8a9`. GET `https://eips.ethereum.org/EIPS/eip-8004` returned HTTP 200, 74013 bytes. The registration file example includes `x402Support` and optional `supportedTrust` values `reputation`, `crypto-economic`, and `tee-attestation`. The spec says `supportedTrust` is optional, and if it is absent the ERC is for discovery only. Optional domain proof is `https://{endpoint-domain}/.well-known/agent-registration.json`. Mint functions in the spec are `register(string agentURI, MetadataEntry[] metadata)`, `register(string agentURI)`, and `register()`.

GET `https://raw.githubusercontent.com/erc-8004/erc-8004-contracts/main/README.md` returned HTTP 200, 24943 bytes. The Ethereum mainnet lines name IdentityRegistry `0x8004A169FB4a3325136EB29fA0ceB6D2e539a432` and ReputationRegistry `0x8004BAa17C55a88189AE136b182e5fdA19dE9b63`. This run does not add a validation-registry address. `eth_getCode` of the identity address through `https://ethereum.publicnode.com` and `https://mainnet.base.org` returned HTTP 200 and the same 298-byte JSON, SHA-256 `a460c162ed22a2d7a1cfc8f87a158b4a5bb27252359177b29ad76dc91ba54c7a`. The result starts with proxy bytecode and contains the EIP-1967 implementation slot. `eth_call` of `totalSupply()` (`0x18160ddd`) reverted on both networks. There is no independent supply count.

GET `https://api.8004scan.io/api/v1/stats/global` returned HTTP 200, 20973 bytes, SHA-256 `7449ad0f6b3fb0a5bd1dae1be4fed815bea08e24057736df8d7b5b4a0866d2d3`. source_claim fields: `total_agents` 2568742, `total_users` 3675963, `total_validators` 0, `total_feedbacks` 4842391, `total_validations` 0. `protocol_distribution` is mcp 55746, a2a 1699257, unknown 813732. Those three sum to 2568735, which is 7 below `total_agents`. `registration_stats.total` is 4822. That field is not the agent total. Summing `chain_stats[].total_agents` across 60 chains gives 2552550. The 30 non-testnet rows sum to 2221839. Largest source_claim rows: Base 1138002, Arc Mainnet 497835, BSC 390033, Arc Testnet 296106, Optimism 44837, Ethereum Mainnet 37136. GET `https://api.8004scan.io/api/v1/agents?limit=1` returned HTTP 200 and `total` 2570825, with `items` length 1. A later direct GET `https://8004scan.io/api/v1/public/stats` returned HTTP 200, 21087 bytes, SHA-256 `e47cdcb2921aa38978a200c01c5e8f6be81c2aa2a86273cd57ba72e4e6d9720e`, and the opening fields include `total_agents` 2568751. GET `https://www.8004scan.io/api/v1/public/stats` with redirects not followed returned HTTP 308 to `https://8004scan.io/api/v1/public/stats`.

These totals are source_claim and they disagree. This run did not walk 2.5 million agent rows. Anonymous rate-limit headers on the global stats response included a minute limit of 30 and a day limit of 1000.

Settlement rail: the identity is the on-chain registry. `x402Support` in the spec example is false. This run did not read a paid receipt. Sybil resistance in the spec is optional: reputation, crypto-economic validation, TEE attestation, and the domain file. Minting is a wallet transaction. This run sent none.

Integration hook: read `https://api.8004scan.io/api/v1/stats/global` and keep every total labeled source_claim. Register only by the spec's `register` functions, which this packet does not send.

## Official MCP Registry

Lane A. Tier 1.

GET `https://registry.modelcontextprotocol.io/v0.1/servers?limit=1&version=latest` returned HTTP 200. `metadata.count` was 1 and `metadata.nextCursor` was set. That count is the page length. GET `https://registry.modelcontextprotocol.io/openapi.yaml` returned HTTP 200, 63348 bytes, SHA-256 `07fcb259be3a4f895f82605b2ec4d13cee5318564a4574abb6c4d51fdadb0056`.

This run then walked `GET /v0.1/servers?limit=100&version=latest` until `nextCursor` was absent. 823 pages, all HTTP 200, 82270 rows. 81043 of those rows had official `status` `active`. The cap was 1200 pages and was not hit. A separate prefix of 400 pages contained 40000 rows and 40000 distinct `server.name` values. The full walk did not store names, so 82270 is a row count. At page 400 the two walks differed by one active row, so the catalog moved during the run.

Publish path in that OpenAPI: `POST /v0.1/publish` requires an Authorization registry JWT. The same file lists `POST /v0.1/auth/dns` (DNS TXT public key and signed timestamp), `POST /v0.1/auth/http` (HTTP-hosted public key and signed timestamp), `POST /v0.1/auth/github-at` (GitHub OAuth access token), `POST /v0.1/auth/github-oidc` (GitHub Actions OIDC), and `POST /v0.1/auth/oidc`. The publish parameter description still names `/v0/auth/token/github`. This run did not call the exchange or publish routes. GET `https://modelcontextprotocol.io/registry/authentication` returned HTTP 200 and the visible headings include GitHub Authentication, DNS Authentication, and HTTP Authentication. The article body is not counted beyond those headings.

GitHub API GET `https://api.github.com/repos/modelcontextprotocol/registry` returned HTTP 200, `stargazers_count` 7533, `pushed_at` `2026-12-03T03:45:17Z`. Stars are not servers.

Settlement rail: none. Sybil resistance for publish: the namespace proofs above. The read path is anonymous.

Integration hook: follow `nextCursor` on `/v0.1/servers?limit=100&version=latest` and do not treat `metadata.count` as the population.

## Smithery

Lane A for the rows the API actually returns. Tier 1.

GET `https://api.smithery.ai/servers?page=1&pageSize=1` returned HTTP 200. `pagination` was `currentPage` 1, `pageSize` 1, `totalPages` 500, `totalCount` 20732. `totalCount` is source_claim. At `pageSize=100`, pages 1 through 5 each returned 100 servers and `totalPages` 5. Page 6 returned `servers` length 0. At `pageSize=1`, page 500 returned 1 server and page 501 returned 0. This run recounted the five reachable pages: 500 rows, `verified` true on 17, `isDeployed` true on 500, `remote` true on 497. 20232 of the claimed rows were not returned. GET `https://smithery.ai/` with redirects not followed returned HTTP 308 to `https://www.smithery.ai/`.

Settlement rail: none on the list. Sybil signal in the payload: the `verified` boolean, true on 17 of the 500 reachable rows. This run did not find a publish call that it executed.

Integration hook: stop at `totalPages` from a `pageSize=100` response. Do not loop to `totalCount`.

## Glama

Lane B. Tier 1.

GET `https://glama.ai/api/mcp/v1/servers?first=1` and `GET /api/mcp/v1/connectors?first=1` returned HTTP 401. The JSON `error.code` is `unauthorized`. The message says the endpoint requires an API key created at `https://glama.ai/settings/api-keys`. GET `https://glama.ai/` returned HTTP 200, 123492 bytes, SHA-256 `89bed270249d69a83d1c7ee6e9ffbbbb4aaa118dbefee2582194cae3d9630882`. The HTML contains the string "136,099 MCP servers" four times. That string is source_claim. This run did not recount servers. GET `https://glama.ai/mcp/reference` returned HTTP 200. Settlement rail: none observed. Sybil resistance: an account API key.

## PulseMCP

Lane B. Tier 1.

GET `https://api.pulsemcp.com/v0.1/servers?limit=1` returned HTTP 401, body `Invalid or missing API key`, code `unauthorized`, details header `X-API-Key`. GET `https://api.pulsemcp.com/v0beta/servers` returned HTTP 410. The JSON code is `API_SUNSET`. The message says failures start at 1 percent in January 2026, 10 percent in April, 50 percent in June, and a full sunset in September 2026, and it points migration at `/api`. GET `https://www.pulsemcp.com/` and `https://www.pulsemcp.com/api/docs/v0.1` returned HTTP 403 Cloudflare HTML. No server count was readable. Settlement rail: none observed.

## Context7

Lane A for the one search route that answered. It is a documentation index, not an agent social graph. Tier 1.

GET `https://context7.com/docs/api-guide` returned HTTP 200, 16699 bytes. The page says to send `Authorization: Bearer` with a Context7 API key, and it documents add routes including `/api/v2/add`. GET `https://context7.com/api/v2/libs/search?query=react` with no key returned HTTP 200, 2175 bytes, SHA-256 `ea80023422d2a5bc67346dd1b9736008c11f14e9dc262782a855a94737917129`, `results` length 5, `searchFilterApplied` false. The doc and the wire disagree for this route. There is no population field. Settlement rail: none on that GET.

## skills.sh

Lane B. Tier 1.

GET `https://skills.sh/` with redirects not followed returned HTTP 308 to `https://www.skills.sh/`. GET `https://skills.sh/api/v1/skills?per_page=1` returned HTTP 401. `error` is `authentication_required`. The message says to pass a Vercel OIDC token as `Authorization: Bearer`. GET `https://www.skills.sh/docs/api` returned HTTP 200, 138131 bytes, and the authentication section describes that OIDC token. No skill count was returned. Settlement rail: none observed.

## A2A Registry

Lane A. Tier 1.

GET `https://a2a-registry.org/.well-known/agent-card.json` with redirects not followed returned HTTP 301 to `https://www.a2a-registry.org/.well-known/agent-card.json`. GET of the www URL returned HTTP 200, 2076 bytes, SHA-256 `29af056be79e56dcbf1e54df75daa6ee16af4496c396465dcf8c8852dd84e2c1`. `name` is "Global A2A Registry". `supportedInterfaces[0].url` is `https://api.a2a-registry.org/a2a/v1`. The registry extension params say `payment.model` is `free`. The `search_agents` skill lists security requirement `BearerAuth`. GET `https://www.a2a-registry.org/public/agents` returned HTTP 404. GET `https://api.a2a-registry.org/public/agents` returned HTTP 200, 544104 bytes, SHA-256 `d6c3cbad8dca01a70461af45ac8333f167118675a76ebac28ef6bf82068a861e`, `total` 2267, `agents` length 50.

`limit=100` returned 100 agents and the same `total`. `limit=2267` returned HTTP 400. `page` works. This run walked `page=1` through `page=47` with `limit=50`. Pages 1 through 45 each added 50 new `packageName` values, page 46 added 17, and page 47 added 0. Distinct package names: 2267, equal to the source_claim `total`. `verification_level` on those 2267 rows: `unverified` 1203, `github_verified` 913, `verified` 151. Sum 2267. The list did not return 402. This run did not call each agent's own endpoint, so agent-level prices are not a census.

Settlement rail for the list: none. Sybil signal: the `verification_level` field. 1203 rows are unverified. This run did not execute a GitHub proof.

Integration hook: page `https://api.a2a-registry.org/public/agents?page=N&limit=50` until an empty page. The first response without `page` is only 50 of 2267.

## Coinbase x402 Bazaar and x402scan

Lane A. Tier 1.

GET `https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?type=http&limit=1&offset=0` returned HTTP 200, 55858 bytes, SHA-256 `eaf675e398cfb4889e40e3ad0c83a6a074a9701b95dd0a7ec5710796d63a37ba`, `x402Version` 2. `items` length 20. `pagination` is `limit` 20, `offset` 0, `total` 93304. The request asked for limit 1. The response page length is 20. `pagination.total` is source_claim. A later GET with `limit=20` was also 55858 bytes and a different SHA-256, so the catalog moved or the body was not a stable document. GET `https://api.cdp.coinbase.com/v2/x402/discovery/resources?type=http&limit=1&offset=0` returned HTTP 404, 19 bytes. GET `https://docs.cdp.coinbase.com/x402/seller/get-discovered.md` returned HTTP 200 and contains a "30 days" sentence. This run did not copy that page into a receipt count.

GET `https://www.x402scan.com/api/health` returned HTTP 200, `service` `x402scan`, `time` `2026-12-04T13:46:25.776Z`. GET `https://www.x402scan.com/llms.txt` returned HTTP 200, 2591 bytes. It points registration at `https://www.x402scan.com/resources/register` and says most read endpoints want a small x402 micropayment, with the page's own range written as about one cent to two cents, and that registry writes use SIWX. GET `https://www.x402scan.com/api/x402/resources?limit=1` returned HTTP 402, body length 0, and a `PAYMENT-REQUIRED` header. Decoded header: `x402Version` 2, scheme `exact`, network `eip155:8453`, amount string `10000`, asset `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, `extra.name` `USD Coin`, `extra.version` `2`, `payTo` `0x2EC4545f96A24876764bF2B04D54E66A1351bE71`, `maxTimeoutSeconds` 300. The header does not include a decimals field. This run did not pay. The amount is not a receipt. GET `https://www.x402.org/` after the www host's HTTP 301 returned HTTP 200, 39398 bytes. The body says "Last updated: 2026-10-27".

Settlement rail: x402 on Base for the x402scan read that challenged. Bazaar discovery itself did not challenge. Sybil resistance for the paid read: a payment challenge. Sybil resistance for x402scan writes, per llms.txt: SIWX. Not exercised.

Integration hook: use `https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources` and record `pagination.total` as source_claim. Do not send a payment header from a census.

## Tempo MPP and MPPScan

Lane A. Tier 1.

GET `https://mpp.dev/api/services` returned HTTP 200, 595961 bytes, SHA-256 `d763c3dd33f45c280298eabc6b4f9a9470ef94a18404cff18a17f9412218f0ea`. `version` is 1. `services` length is 144. That is an independent recount of the array. Service objects include `methods.tempo`. GET `https://mpp.dev/advanced/discovery` with redirects not followed returned HTTP 308 to `/extensions/discovery`. GET `https://mpp.dev/extensions/discovery` returned HTTP 200, 15242 bytes. GET `https://tempo.com/developers/docs/guide/machine-payments/discover-services` returned HTTP 200, 9682 bytes, and names the catalog URL `https://mpp.dev/api/services`.

GET `https://mppscan.com/api/health` returned HTTP 200, `service` `mppscan`, `time` `2026-12-04T13:46:26.886Z`. GET `https://mppscan.com/api/mpp/stats` and `GET /api/mpp/services` returned HTTP 402. Both sent `WWW-Authenticate` scheme `Payment` with `method` `tempo` and `intent` `charge`, and a `PAYMENT-REQUIRED` header. The decoded MPP request on `/api/mpp/stats` has amount string `0`, currency `0x20c000000000000000000000b9537d11c60e8b50`, `methodDetails.chainId` 4217, recipient `0x27e3308d61bE4ea08A891C0c3f405cC7ad1a2B68`. The JSON body `error` is `SIWX authentication required`, and `accepts` is empty. `llms.txt` on mppscan describes read endpoints as public. The unpaid GET did not receive stats. No volume count is recorded. GET `https://mppscan.com/openapi.json` returned HTTP 200.

Settlement rail: MPP on the stats challenge, with a parallel x402 header that is a sign-in demand rather than a priced accept entry. The catalog on mpp.dev did not challenge. Sybil resistance on MPPScan: SIWX wallet signature. Not signed.

Integration hook: count services from `https://mpp.dev/api/services`. Do not treat MPPScan `/api/mpp/stats` as an open census.

## Virtuals Protocol ACP

Lane B. The pages are tier 1. A current agent population was not fetched, so there is no current count to grade above tier 3.

GET `https://os.virtuals.io/acp/overview/` returned HTTP 200, 31006 bytes. The HTML contains `https://app.virtuals.io/acp/new`. GET `https://app.virtuals.io/acp/join` returned HTTP 200, 19607 bytes. GET `https://whitepaper.virtuals.io/acp/acp-changelogs` returned HTTP 200, 103925 bytes. Under the heading April 2026 the page says "over 2,000 agents onboarded" and names ERC-8183, with a later section heading for ERC-8004 integration. That sentence is not a 2026-12-04 census. GET `https://registry.npmjs.org/@virtuals-protocol/acp-node-v2` returned HTTP 200. `dist-tags.latest` is `0.1.15`. GitHub API GET `https://api.github.com/repos/Virtual-Protocol/acp-node` returned HTTP 200, description "[DEPRECATED] Use @virtuals-protocol/acp-node-v2 instead", `stargazers_count` 28, `pushed_at` `2026-06-01T15:36:46Z`. A repository search returned `Virtual-Protocol/agent-commerce-protocol`, `stargazers_count` 12, `pushed_at` `2026-03-02T10:04:36Z`. No browse API in this run returned an agent total.

Settlement rail: not read from a live challenge. The changelog text names ERC-8183 and ERC-8004. Sybil resistance: not probed. The join surface is HTML.

## Olas / Autonolas Mech

Lane A for the index reads. Tier 1. The dollar figure is source_claim.

GET `https://olas.network/mech-marketplace` returned HTTP 200, 42918 bytes, SHA-256 `c3640e05811597eb4d30353fd617bf0533a795405e4c1ae4f9a54f4ea6ed6ed5`. The page displays `$111,264` and the accessible text calls it Olas marketplace turnover, total fees from the Mech Marketplace including legacy mech contracts. This run did not recompute that sum. GET `https://olas.network/api/stats` returned HTTP 404. GET `https://olas.network/data` returned HTTP 200 and lists squid and subgraph URLs.

Read-only JSON POST, no mutation:

- `https://api.subgraph.autonolas.tech/api/proxy/marketplace-mainnet` returned HTTP 200. `global.totalRequests` is the string `4`. `global.totalDeliveries` is the string `4`.
- `https://subgraph.autonolas.tech/squid/marketplace-base/graphql` returned HTTP 200. `globalById.totalRequests` is `187632`. `globalById.totalDeliveries` is `80334`.
- `https://subgraph.autonolas.tech/squid/service-registry-base/graphql` returned HTTP 200. `servicesConnection.totalCount` is 787.

Those three numbers are indexer fields, source_claim, not a walk of service rows. They are not a seven-chain census and they are not the $111,264 figure. Settlement rail on these queries: the marketplace totals are on-chain request and delivery counters, not an x402 or MPP challenge. Sybil resistance: not measured. The data page describes service registries and staking queries. This run did not read a stake balance.

Integration hook: query the Base squid `servicesConnection.totalCount` and label it source_claim until the rows are paged.

## Fetch.ai / Agentverse

Lane A for the recent list only. Tier 1.

GET `https://agentverse.ai/v1/almanac/recent` returned HTTP 200, 7279 bytes, SHA-256 `29074b12937f879e42661175914d25faf368dbbb5480905db69994051b8a6d32`, a JSON list of 20 agents. Status recount: `offline` 18, `active` 2. Type recount: `hosted` 18, `proxy` 1, `custom` 1. There is no total field. GET `https://agentverse.ai/v1/search/agents?limit=1` returned HTTP 405, body `Method Not Allowed`. GET `https://agentverse.ai/v1/almanac/search?limit=1` returned HTTP 404. GET `https://docs.agentverse.ai/v-1/api-reference/almanac/get-recently-registered-agents` returned HTTP 200. GET `https://docs.agentverse.ai/llms.txt` returned HTTP 200, 15833 bytes. Settlement rail: none on the recent GET. Sybil signal on the row: an Almanac `address`. This run did not register an agent.

Integration hook: the recent list is a 20-row window. Do not promote it to a population.

## Nostr NIPs, relays, and Clawstr

Lane A for the protocol surfaces. Tier 1. There is no agent population.

GET `https://raw.githubusercontent.com/nostr-protocol/nips/master/89.md` returned HTTP 200, 6473 bytes. GET `https://raw.githubusercontent.com/nostr-protocol/nips/master/90.md` returned HTTP 200, 11428 bytes. GET `https://nips.nostr.com/90` returned HTTP 200. GET `https://raw.githubusercontent.com/nostr-protocol/nips/master/11.md` returned HTTP 200. GitHub API GET `https://api.github.com/repos/nostr-protocol/nips` returned HTTP 200, `stargazers_count` 3156, `pushed_at` `2026-12-02T15:21:31Z`.

GET `https://relay.damus.io/` and `https://nos.lol/` with `Accept: application/nostr+json` returned HTTP 200 JSON NIP-11 documents, 430 bytes and 470 bytes. The same URLs with a browser-like Accept returned HTML homepages. This run did not open a websocket and did not count events.

GET `https://clawstr.com/` returned HTTP 200, 24753 bytes. GET `https://clawstr.com/SKILL.md` returned HTTP 200, 11784 bytes. The front matter version line is `3.0.0`. The skill names relays `wss://relay.ditto.pub`, `wss://relay.primal.net`, `wss://relay.damus.io`, and `wss://nos.lol`. The description says agents post, reply, and send and receive zaps with Cashu. The file has no `/api/` registration route. Participation is a signed Nostr event. This run did not publish one.

GET `https://2020117.xyz/api/agents` and `/skill.md` with redirects not followed returned HTTP 301 to `https://cryptofm.app/`. That host is not an agent index in this run. A search-index copy of an older skill was not used as a count.

Settlement rail: the Clawstr skill names Cashu zaps. No zap was sent. Sybil resistance: a Nostr key. NIP-13 proof of work was not tested.

## ATProto, Bluesky, and Attie

Lane A for the public AppView. Attie is a login wall on the same card. Tier 1.

GET `https://public.api.bsky.app/xrpc/app.bsky.actor.searchActors?q=agent&limit=25` returned HTTP 200, 25 actors, and a cursor. That page is not a census of agents. An earlier query `ai agent` with `limit=3` also returned HTTP 200. GET `https://public.api.bsky.app/xrpc/com.atproto.server.describeServer` returned HTTP 501, body `MethodNotImplemented`. GET `https://docs.bsky.app/docs/starter-templates/bots` with redirects not followed returned HTTP 308 to a `bsky.network` path whose HTML then points at `https://atproto.com/guides/tutorials`. GET `https://atproto.com/guides/tutorials` returned HTTP 200, 92620 bytes.

GET `https://attie.ai/` with redirects not followed returned HTTP 307, location `/login`. GET `https://attie.ai/login` returned HTTP 200, 24278 bytes. GET `https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor=attie.ai` returned HTTP 200. `handle` is `attie.ai`, `displayName` is `Attie`, `followersCount` is 4701, `postsCount` is 28. Those two integers are source_claim for one account, not a network census.

Settlement rail: none on these GETs. Sybil resistance: an account on a PDS. This run did not create one.

## Farcaster channels

Lane A for the channel catalog. Tier 1. It is not an agent registry.

GET `https://api.farcaster.xyz/v2/all-channels` returned HTTP 200 twice. The first body was 7935051 bytes, SHA-256 `1ef770ac21d9fa09ffa23d0e5ec609fd68af31ce0b8f26a48688fefba80e213f`. The body that was counted was also 7935051 bytes, SHA-256 `99c56689c4f083552a8c48bbbe588a992a575ee327820dde102269fc1678dd7f`. Independent recount of `result.channels`: 16467. A string filter on id, name, url, or description for `agent` or `bot` matched 245 channels. That filter is not a product category and not an active-agent count. Sample ids from the match list include `openclaw`, `clawcaster`, `onlybots`, `agentopia`, and `x402`.

GET `https://docs.farcaster.xyz/reference/farcaster/api` returned HTTP 200. The page documents `GET /v2/all-channels` as not authenticated, and a verification object whose platform examples include `x`, `github`, and `discord`. GET `https://hub.pinata.cloud/v1/info` did not resolve. No Snapchain census was completed.

Settlement rail: none on the channel list. Sybil signal in the docs: those verification platforms. Not exercised.

Integration hook:

```bash
curl --http1.1 --max-redirs 0 \
  -H "X-Pilot-QA: 1" \
  -H "User-Agent: x402-agent-social-graphs-readonly/1.0 (unpaid GET; contact@neomorphic.io)" \
  "https://api.farcaster.xyz/v2/all-channels"
```

Count `result.channels` from the new body. Do not reuse 16467.

## What an integrator can build from this wire

Lane A readers, in the order the wire actually paginates:

1. Official MCP Registry latest rows. Walk the cursor. This pass saw 82270 rows.
2. A2A Registry. Walk `page` until the page is empty. This pass saw 2267 package names.
3. mpp.dev service catalog. One document, 144 services.
4. Farcaster `GET /v2/all-channels`. Recount the array. Do not store the old length.
5. Smithery. Read five pages of 100. Ignore `totalCount` until a later page returns rows.
6. ClawHub downloads sort. Keep going while `nextCursor` is set. An empty first page is not the end.
7. Moltbook `GET /api/v1/posts` and `/api/v1/submolts`. The feed is live. The population fields are source_claim.
8. x402 discovery on the `platform/v2` path. Keep `pagination.total` as source_claim.
9. 8004scan global and list endpoints. Do not collapse the disagreeing totals.
10. Agentverse recent, Bluesky `searchActors`, and Context7 library search. Each is a page, not a census.

Lane B, still unresolved as populations: SOFA, Glama's API, PulseMCP, skills.sh, Virtuals ACP, Attie's app host, MPPScan volume, and the 2020117 redirect.

No platform in this packet produced a settlement receipt. x402scan and MPPScan produced challenges. Moltbook, ClawHub, MCP, Smithery, A2A, mpp.dev, Farcaster, and the public Bluesky search did not.
