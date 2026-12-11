# Dec 11 wave 4 live ecosystem scout

Read-only GET and HEAD scout. Window `2026-12-11T14:17:36Z` through `2026-12-11T14:26:52Z` (6:17 AM to 6:26 AM Pacific). Base `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`. Branch `research/phase2-w4-live-ecosystem-wave5-scout`.

`posted: false`. `pr_submitted: false`. `post_requests: 0`. `paid: false`.

161 requests: 158 GET, 3 HEAD, 0 POST. Every request sent `X-Pilot-QA: 1` and `User-Agent: cursor-fleet-readonly/1.0`. GitHub API calls also sent `Accept: application/vnd.github+json` and the VM's existing credential. No login request was sent.

Stored prose folds U+2014 and U+2013 to an ASCII hyphen. Emails, IPv4 addresses, and 40-hex `0x` values are removed. 225 MCP remote query strings are dropped. Full request metadata is in `evidence/probe-log.json`. Headline hashes below are the fetched body hashes.

## 1. Custom GPT day-of signal

The help FAQ is still future tense at 6:17 AM Pacific.

`GET https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq` returned HTTP 200, `Date: Fri, 11 Dec 2026 14:17:36 GMT`, 92624 bytes, SHA-256 `dbef61376d962ba310eab696f71769e11fc2c4741411eb34f255eb7e2b798d24`. The HTML contains:

- `Updated: 8 days ago`
- `Custom GPTs are scheduled to retire on Dec 11, 2026.`
- `Dec 11, 2026: Standard scheduled retirement.`
- `GPT custom actions do not transfer through the migration workflow.`

`GET https://help.openai.com/en/articles/9442513-configuring-actions-in-gpts` returned HTTP 200 at the same `Date`, 71134 bytes, SHA-256 `ba71e00d1c931dfb05d68133beba3cde8e2cf264170f27a4b3ac37d24501b63b`. The HTML contains `x-openai-isConsequential` twice. Counts of `oneOf`, `1 MB`, and `30 operation` are 0.

`GET https://developers.openai.com/api/docs/guides/custom-mcp-server` returned HTTP 200, `Date: Fri, 11 Dec 2026 14:17:36 GMT`, 389893 bytes, SHA-256 `38307cc39a7558af8bc29dc55e5a9d8c22ba03ac6c48798576cae4a58a743ba3`. The HTML contains `readOnlyHint` once and the sentence `Write actions by default require confirmation.` once.

### Named topics

| Topic | Last post (UTC) | Posts in topic document | Day-of shape |
| --- | --- | --- | --- |
| [1403291](https://community.openai.com/t/1403291) | 2026-11-18T15:04:51.339Z | 2 | Custom-header action has no plugin credential slot. No Dec 11 post. |
| [1424179](https://community.openai.com/t/1424179) | 2026-12-02T21:49:58.369Z | 1 | Plus subscriber, external REST action, no same-plan replacement. No Dec 11 post. |
| [1425945](https://community.openai.com/t/1425945) | 2026-12-09T10:55:25.080Z | 5 | Upload message: skills-only plugins are not being accepted. No Dec 11 post. |
| [1399984](https://community.openai.com/t/1399984) | 2026-12-10T12:35:01.434Z | 115 | Latest fetched post number is 124 at that same timestamp. No Dec 11 post. |
| [1428978](https://community.openai.com/t/1428978) | 2026-12-10T15:00:48.480Z | 1 | Migration error string below. Still one post at 14:23:10 GMT. |
| [1429226](https://community.openai.com/t/1429226) | 2026-12-10T22:02:36.754Z | 1 | Asks what time on December 11 custom GPTs become read only. No reply. |
| [1429344](https://community.openai.com/t/1429344) | 2026-12-11T03:19:41.030Z | 1 | Dec 11 post. Asks for pinned plugins and one-click launch. |
| [1429415](https://community.openai.com/t/1429415) | 2026-12-11T07:27:07.455Z | 1 | Dec 11 post. Scanner never reaches `/mcp`. |
| [1429487](https://community.openai.com/t/1429487) | 2026-12-11T10:30:52.042Z | 1 | Dec 11 post. Pre-dispatch block before the local tool runs. |
| [1429594](https://community.openai.com/t/1429594) | 2026-12-11T14:19:02.756Z | 1 | Dec 11 post, 4 minutes before this search. Stdio directory block. |

Topic JSON fetches are HTTP 200. Byte lengths and SHA-256 are in `evidence/openai-discourse.json`.

Exact strings from the fetched `cooked` HTML:

- Topic 1428978: `author.display_name contains a control or unsupported formatting character (U+202A).` The author says account name, builder profile name, and API platform profile name were already changed. The post is still the only post.
- Topic 1429594: `Command MCP Server detected … Please contact your OpenAI representative to submit plugins with command line MCPs.`
- Topic 1429415: `Rescan returns HTTP 200 in the portal, then Findings reports "The latest scan did not complete."` The same post says ingress logs show no scan request, while Reconnect completed the authorization-code exchange and the portal still shows `Authorization required` for continuous review.
- Topic 1429487: `ChatGPT blocked this call before it reached your computer, so nothing has run.`

### Searches at 14:17:36 GMT and 14:23:11 GMT

| Query | HTTP | Bytes | Topics |
| --- | --- | --- | --- |
| `custom GPT migration after:2026-12-09` | 200 | 13676 | 9 |
| `custom GPT MCP Actions after:2026-12-10` | 200 | 372 | 0 |
| `"custom actions" after:2026-12-10` | 200 | 368 | 0 |
| `MCP after:2026-12-10` | 200 | 23522 | 17 |
| `after:2026-12-10 custom gpt` | 200 | 29815 | 21 |

The zero-result Actions queries are the day-of developer signal: the new Dec 11 threads are about plugin directory checks, OAuth review, and pre-dispatch blocks, while the phrase `custom actions` has no post after Dec 10 in that search.

## 2. ERC-8004 and 8004scan

`GET https://api.8004scan.io/api/v1/stats/global` HTTP 200, `Date: Fri, 11 Dec 2026 14:17:36 GMT`, 20999 bytes, SHA-256 `22e865119a979959c34adcc522b242e258588600d09427019affded7726832e5`.

| Field | Value |
| --- | --- |
| total_agents | 2590712 |
| total_users | 3696908 |
| total_feedbacks | 5593162 |
| total_validators | 0 |
| total_validations | 0 |
| daily_new_agents | 7892 |
| daily_feedbacks | 568037 |
| daily_validations | 0 |
| average_feedback_score | 98.3736444575742 |
| average_validation_score | null |
| protocol mcp | 56600 |
| protocol a2a | 1708121 |
| protocol unknown | 825977 |

Protocol sum is 2590698, which is 14 under `total_agents`. Chain stats cover 60 chains and sum to 2574513 agents (2232030 mainnet, 342483 testnet), 16199 under `total_agents`. Chain OASF sum is 19372. OASF is a chain field and is absent from `protocol_distribution`.

`GET https://8004scan.io/api/v1/public/stats` HTTP 200, same `Date`, 21113 bytes, SHA-256 `0500f8332c5ea31910df48b75e8f95d67b040f62a609584711de04d9d18c3c3f`. Wrapped `data` matches the global counts. `meta.version` is `1.0.0` and `meta.timestamp` is `2026-12-11T14:17:36.712Z`. `GET https://www.8004scan.io/api/v1/public/stats` HTTP 200 after 1 redirect to the apex path. The numeric `data` matches. `HEAD` on the global stats URL returned HTTP 405.

`registration_stats` on the global body: total 4822, resolved 4306, unresolved 516, owner_verified 2953, reciprocal_verified 301.

Other totals from the same minute, all HTTP 200:

| Endpoint | Date | Bytes | Total field |
| --- | --- | --- | --- |
| `GET /api/v1/agents?limit=8` | 14:17:36 GMT | 9347 | 2583583 |
| `GET /api/v1/agents/leaderboard?limit=5&is_testnet=false` | 14:23:12 GMT | 7432 | 1692363 |
| `GET /api/v1/feedbacks?limit=8` | 14:17:38 GMT | 15656 | 5580016 |
| `GET /api/v1/agents?limit=3&min_validations=1` | 14:23:15 GMT | 3702 | 2592034 |

The feedback list total is 13146 under `total_feedbacks`. The default agent list total is 7129 under `total_agents`. OpenAPI 3.1.0, info version `0.4.412`, 224 paths, SHA-256 `bd2753c77567bb11335bb66e83598009265e48d8ccb0d89f1e61d23e496d0366`, says `sort_by` defaults to `created_at`. The unfiltered agent page is a newest page, and every returned `rank` is null.

`GET /api/v1/validators?limit=5` and `GET /api/v1/validations?limit=5` returned HTTP 404, 22 bytes, body `{"detail":"Not Found"}`. `GET /api/v1/leaderboards/validators?limit=5` returned HTTP 200, 43 bytes, body `{"total":0,"limit":5,"offset":0,"items":[]}`. `GET` with `sort_by=validation_score` and `GET /api/v1/stats/feedbacks/tags` both hit curl exit 28 at 40 seconds with 0 bytes and no `Date` header.

`min_validations=1` returned three rows with `total_feedbacks` 0 and no validations field. The global validation counters stay 0.

### Registration files on the leaderboard

Leaderboard ranks 1 to 3 were fetched at 14:26:50 GMT. All three off-chain documents use `type` `https://eips.ethereum.org/EIPS/eip-8004#registration-v1`, `active: true`, and `x402Support: false`.

| Rank | Name | Chain | Token | Feedbacks | Score | Trust values | Service names | URI scheme |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | OpenOdds.Ai | 1 | 22771 | 49 | 93.75 | tee-attestation, reputation, crypto-economic | A2A, Web, API, MCP | ipfs |
| 2 | MARKOV | 42220 | 6386 | 1063 | 93.69 | reputation | A2A, MCP, OASF, web, agentWallet | data |
| 3 | Clawdia | 8453 | 2290 | 661 | 93.66 | reputation, crypto-economic, tee-attestation | MCP, A2A, OASF, web | ipfs |

A2A paths in those three files are `/.well-known/a2a-agent-card.json`, `/.well-known/agent-card.json`, and a nested `/agents/clawdia/.well-known/agent-card.json`. MCP paths are `/mcp`, `/.well-known/mcp.json`, and `/mcp/clawdia`. OASF versions are `0.8.0` and `v0.8.0`. Service name case is `Web` on one file and `web` on the other two. One service name is `agentWallet` and its endpoint was an `eip155` URI. The address is redacted.

The highest feedback count on `sort_by=total_feedbacks` is a different agent, 382492 feedbacks and `total_score` 5.02. Rank is a score, and the score is independent of validation count.

### Tags and the validation ABI

The newest feedback page (8 rows, parsed 13:43Z to 14:13Z) uses tag pairs `theft` / `insula-world`, `starred` / empty, `tmp.task.requester` / `tmp.mode.bounty`, `credit.statement` / `unsecured`, and one 32-byte hex tag1. Every row has parse status `warning` and code `IF_DIRECT_CANONICAL_MINIMAL`.

`GET https://raw.githubusercontent.com/ethereum/ERCs/master/ERCS/erc-8004.md` HTTP 200, `Date: Fri, 11 Dec 2026 14:17:36 GMT`, 24470 bytes, SHA-256 `249dc3d96ad7bbe4afd25cacd14be942eb87751abcf1608bab19a610f3c3f8a9`. Suggested feedback `tag1` values in that file are `starred`, `reachable`, `ownerVerified`, `uptime`, `successRate`, `responseTime`, `blocktimeFreshness`, `revenues`, and `tradingYield`. The only overlap with the live page is `starred`.

Validation `tag` is a different string. `validationResponse(requestHash, response, responseURI, responseHash, tag)` is optional on `tag`. The contracts README (`GET https://raw.githubusercontent.com/erc-8004/erc-8004-contracts/main/README.md`, HTTP 200, 24943 bytes) says the Validation Registry section is still under active update, lists `validationRequest`, `validationResponse`, `getValidationStatus`, `getSummary`, `getAgentValidations`, and `getValidatorRequests`, and names the source file `ValidationRegistryUpgradeable.sol`. Deployed address lines in that README are for the identity and reputation registries. Those addresses are redacted here. No wild validation tag was observed, because both counters and the validator leaderboard are 0.

## 3. ClawHub, skills.sh, and Context7

`GET https://clawhub.ai/api/v1/skills/-/categories` HTTP 200, `Date: Fri, 11 Dec 2026 14:17:37 GMT`, 2001 bytes, SHA-256 `f657cd50ab6c1ab3bc630988407d20c6e9561d02184d1c554ced616aa1a8c89c`. Fourteen slugs: integrations, automation, research, development, productivity, communication, creative, knowledge, agents, operations, security, finance, lifestyle, other.

`sort=downloads` first row is slug `self-improving-agent`, categories `agents` and `knowledge`, stats downloads 498409, installs 18567, stars 4028. `sort=stars` and `sort=recommended` returned the same 15 slugs in the same order, with different body hashes (`76c21853d0a6b9ff70b301a49d3e6be72f9a7067f1c605f4b837126d20629822` and `37a8339b851e48fa7156307991675321e396635cef3e605a25838656304e152d`). `sort=trending` starts with `sonoscli`, which is absent from the downloads top 15.

`GET https://clawhub.ai/api/v1/trending?kind=skills` HTTP 200, 25818 bytes. `generatedAt` `2026-12-11T13:40:03.556Z`, `rankingVersion` `skills-trending-v6`, `windowHours` 24, `totalItems` 1620. Rank 1 is `text-to-image-free`, lane `clawhub-trending`, lifetimeInstalls 40, trending24hDownloads 558, trending24hInstalls 0, trust `clawHubVerdict` `clean` and `installability` `installable`. The fetched `docs/http-api.md` (HTTP 200, 93423 bytes, SHA-256 `88d2cf264a0d468269462f4af516e297e6034e05e56d67173ea41ab0eaba53f2`) says `sort=trending` ranks installs in the last 7 days, and the trending feed ranks the latest 24 completed UTC hours.

`GET /api/v1/search?q=mcp&limit=10` puts slug `mcp` at score 6120 with 227 downloads, and slug `mcporter` at score 4080 with 72525 downloads. Search score is a separate signal from lifetime downloads. Result trust exposes `installability`.

`GET https://skills.sh/api/v1/skills` for `all-time`, `trending`, `hot`, `search`, and `curated` each returned HTTP 401, 206 bytes, SHA-256 `9b050cfd797553100d46b3f91557b0e38f4e67e8331994f77431595f71972f7b`, `Date: Fri, 11 Dec 2026 14:17:37 GMT`. Error code `authentication_required`. The message says to pass a Vercel OIDC bearer token. The docs page `GET https://www.skills.sh/docs/api` returned HTTP 200, 138131 bytes, and the word `oidc` occurs 52 times.

Context7 answered without a bearer token:

| URL | HTTP | Date | Bytes | Shape |
| --- | --- | --- | --- | --- |
| `/api/v2/libs/search?query=react` | 200 | 14:17:39 GMT | 2198 | 5 results. First id `/reactjs/react.dev`, stars 11311, trustScore 9.7, benchmarkScore 81.61, totalTokens 755121, totalSnippets 5023, lastUpdateDate `2026-12-11T01:07:05.913Z`, state `finalized`. SHA-256 `033eb246edd1d14df7ef298afcbbdf3d6ed5e3d08082d3d151642e408887e13f`. |
| `/api/v1/search?query=react` | 200 | 14:17:37 GMT | 16871 | 30 results. SHA-256 `05d8d451aded58657fc375339e10b7f8ca75e27b6cfdbaf0309de5c3411f5693`. |
| `/api/v3/search?...&type=json` | 200 | 14:17:39 GMT | 29406 | 1 code snippet and 35 info snippets. Info libraries: `/websites/llmstxt` 32, `/answerdotai/llms-txt` 2, `/llmstxt/llmstxt_llms_txt` 1. Code rank 8, library `/answerdotai/llms-txt`. SHA-256 `c095ce94b9b765d8c88e07535a8c6e62003806be8b85cd1c998170fa0224a71c`. |

Full request metadata for every row above is also in `evidence/skills-discovery.json`.

## 4. MCP registry, SEP-2127, and A2A cards

`GET https://registry.modelcontextprotocol.io/v0.1/servers?updated_since=2026-12-11T00:00:00Z&version=latest&limit=100` was followed until `nextCursor` was absent. 18 pages, HTTP 200, cursor remaining false. Unique `name` + `version` rows: 1711. All 1711 have `updatedAt` on 2026-12-11. `publishedAt` is on 2026-12-11 for 1694. Status: active 1691, deleted 10, deprecated 10. `isLatest` true on all 1711. Remote type `streamable-http` on 1167 and absent on 544. Unique https hosts: 884. `mcp.apify.com` accounts for 213 of those remotes. Seven remotes use the literal hostname `{host}`. Hour 12 UTC has 264 updates. Hour 14 UTC has 66, and the walk ended at 14:26Z. The row list is `evidence/mcp-dec11.json`.

### Eight Dec 11 https remotes

Paths probed: `<remote>/server-card`, `<origin>/.well-known/ai-catalog.json`, `<origin>/.well-known/agent-card.json`. Fetched 14:26:50 GMT to 14:26:52 GMT.

| Registry name | server-card | ai-catalog.json | agent-card.json |
| --- | --- | --- | --- |
| `ag.rainbow/swap` | 200 JSON, 338 bytes, media type `application/mcp-server-card+json`, no `specVersion`, schema `https://api.rainbow.ag/api/mcp/server-card.schema.json` | 404 HTML | 404 HTML |
| `ai.agilex.service/docs` | 200 HTML, 2678 bytes | 404 HTML | 404 HTML |
| `ai.aistlabs/aistlabs` | 404 JSON, 22 bytes | 404 JSON | 404 JSON |
| `ai.anywhereintelligence/switchboard` | 404 HTML | 200 HTML, 35561 bytes | 200 HTML, 35561 bytes |
| `ai.azwell.apps.cytric/cytrix` | 404 JSON | 404 HTML | 200 JSON, 2541 bytes, keys include `version` `1.2.0`, no `protocolVersion` |
| `ai.botpatch/issues` | 200 JSON, 511 bytes, `application/mcp-server-card+json`, no `specVersion`, schema `https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json` | 200 JSON, 293 bytes, `specVersion` `1.0` | 404 HTML |
| `ai.confs/confs-ai` | 404 HTML | 404 HTML | 404 HTML |
| `ai.constructionmagazine/mcp` | 404 JSON | 404 HTML | 404 HTML |

The one JSON catalog, `GET https://botpatch.ai/.well-known/ai-catalog.json`, SHA-256 `9134863fed458adde990a6c7383785c05a29c18972e20cd6dc972b8aa23251b0`, has `specVersion` `1.0`, `host.displayName` `BotPatch`, one entry with `identifier` `urn:air:botpatch.ai:mcp:mcp`, `type` `application/mcp-server-card+json`, and `url` `https://botpatch.ai/mcp/server-card`. The entry has no `displayName` and no `data`. The paired server card has no `specVersion`.

### Spec texts fetched the same hour

`GET https://ai-catalog.io/spec/` HTTP 200, `Date: Fri, 11 Dec 2026 14:17:39 GMT`, 132784 bytes, SHA-256 `de14a3c40b64e16255f52d65fd5344edeaf2542e9084f7f5a791383cdf8b39b2`. The visible status text says this is the official AI Catalog v0.9 specification, a release candidate for v1.0, and that release-candidate implementations use `specVersion` `0.9`. The same page says the final v1.0 specification will use `specVersion` `1.0`.

`GET https://raw.githubusercontent.com/modelcontextprotocol/ext-server-card/main/docs/discovery.md` HTTP 200, same `Date`, 13590 bytes, SHA-256 `e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18`. Both embedded catalog examples set `specVersion` to `1.0`.

`GET https://modelcontextprotocol.io/seps/2127-mcp-server-cards` with `Accept: text/markdown` HTTP 200, `Date: Fri, 11 Dec 2026 14:24:42 GMT`, 18365 bytes, SHA-256 `3e2c6d76ad23637b4b9fa248f7825c91e9d700477fc7a0921130d698210c125a`. Counts: `/.well-known/ai-catalog.json` 2, `/server-card` 2, `specVersion` 0, `0.9` 0, `1.0` 0, `server-card.json` 0. The single `breaking` hit is the sentence that breaking changes require a new extension identifier.

`GET https://agent-card.github.io/awesome-ai-catalogs/ai-catalog.json` and the raw `main` copy are the same body: HTTP 200, 13293 bytes, SHA-256 `22e528754c239963bd2603317e278d8f16230460c9c77e63f4df1e1c3932ca14`, `specVersion` `1.0`, 28 entries, all type `application/ai-catalog+json`. The newest commit on that path is `a143260ad53d2e3762d0887acd6409ffca30afd6` at `2026-11-30T00:13:34Z`. That `1.0` document is older than Dec 11.

`Agent-Card/ai-catalog` pull request 151 merged `2026-12-10T19:29:49Z`, tip commit `579333fa30f843e7573deab9e2b2aa6b1b28f2a2` at `2026-12-10T19:29:48Z`. Nine files changed. None of the patches contain the string `specVersion`. The patch text makes entry `displayName` optional for every artifact type, including MCP server cards, and requires `version` when one identifier lists multiple releases.

### A2A directories

`GET https://api.a2a-registry.org/public/agents?page=1&limit=20` HTTP 200, `Date: Fri, 11 Dec 2026 14:17:39 GMT`, 177380 bytes, SHA-256 `0eb2d9d103f12e95df2831d6941bbddcb8e1106b2f0d8879a5bdcc7593bbcec6`. `total` 2382. The page is ordered by `createdAt` descending. Two rows are dated 2026-12-11:

| created_at | name | category | protocol | last check | manifest host |
| --- | --- | --- | --- | --- | --- |
| 2026-12-11T13:07:02Z | CHAMPX STEP | Finance | a2a | null | champx3d.site |
| 2026-12-11T06:01:49Z | Neuralese Academy | Development | a2a | null | neuraleseacademy.com |

Both manifest paths contain `agent-card`. The third row is `2026-12-10T09:26:02Z`. `GET` page 2 with `limit=5` at 14:24:40 GMT returned `total` 2383 and starts at `2026-12-08T15:27:22Z`, which is the sixth row of page 1. The directory total increased by 1 during this scout. `GET https://api.a2a-registry.org/a2a/v1` returned HTTP 401, 286 bytes.

`GET https://a2acards.com/.well-known/agent-card.json` HTTP 200, `Date: Fri, 11 Dec 2026 14:17:38 GMT`, 1681 bytes, SHA-256 `386d0c5a9ef97365b17d1f60e8da69aa9402c7a86cee8042b3c9bcb2056bacc0`, version `0.1.0`. The description says the catalog is at `/registry/index.json`. `GET https://a2acards.com/registry/summary.json` returned HTTP 403, same `Date`, 5116 bytes, SHA-256 `af8d74233762f89de2a3f892cefc6465764dae15017caf3d2eaf797daa6498a9`. `GET https://a2acards.com/registry/index.json` returned HTTP 403, `Date: Fri, 11 Dec 2026 14:24:40 GMT`, 5104 bytes, SHA-256 `af60b077c1e806cb76870612998e927ca155b5e58b330f4141796bf6d76283b5`. Both 403 bodies are HTML titled `Just a moment...`. `GET https://a2acards.com/.well-known/ai-catalog.json` returned HTTP 404, `Date: Fri, 11 Dec 2026 14:17:38 GMT`, 5090 bytes, SHA-256 `15f58c8325b321de7c8f1fb1e080022a8d4a7e15675183a7393613781b0cb863`. `GET https://a2a-registry.org/.well-known/agent-card.json` and `GET https://www.a2a-registry.org/.well-known/agent-card.json` share SHA-256 `29af056be79e56dcbf1e54df75daa6ee16af4496c396465dcf8c8852dd84e2c1`, 2076 bytes, HTTP 200, `Date: Fri, 11 Dec 2026 14:17:38 GMT`.

## 5. Merged pulls, Dec 5 through Dec 11

Search qualifier `is:pr is:merged merged:2026-12-05..2026-12-11`. `incomplete_results` is false on every repo below. No returned title contains `breaking`.

| Repo | Search total | Window commits | Tip commit date | Notes |
| --- | --- | --- | --- | --- |
| `coinbase/x402` | 0 | 0 | 2026-10-15T17:26:05Z `0e6e8c55d86b4f14234fb6e49a4052074fb93e57` | Fork of `x402-foundation/x402`. `pushed_at` `2026-12-03T19:37:16Z`. Default-branch window is empty. |
| `x402-foundation/x402` | 46 | 46 | 2026-12-10T20:47:33Z `6db240ae6b70fd8b5bc9eb02b9224c53a9d664da` | `pushed_at` `2026-12-10T21:05:07Z`. `updated_at` `2026-12-11T13:30:57Z` is repository metadata. No merged pull has `merged_at` on Dec 11. |
| `tempoxyz/mpp` | 12 | 12 | 2026-12-10T00:29:24Z `b99c96cfea0bd945fb6b6c6765f05802df54666b` | Latest merge is a layout fix, pull 1371. |
| `Agent-Card/ai-catalog` | 2 | 5 | 2026-12-10T19:29:48Z `579333fa30f843e7573deab9e2b2aa6b1b28f2a2` | Pull 151, catalog listing metadata. Pull 152, TypeScript SDK docs. |
| `modelcontextprotocol/ext-server-card` | 0 | 0 | 2026-11-19T00:11:33Z `28db12c9b4a379489d46e49bf1bd4a991f05c9b7` | `pushed_at` `2026-12-10T12:43:05Z` with an empty default-branch window. |

`GET https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md` HTTP 200, 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`. `GET https://docs.cdp.coinbase.com/x402/seller/get-discovered.md` HTTP 200, 21350 bytes, SHA-256 `d86f15e66859132acdeb225fdb5a36e159f6b3d376143a98d01902e624590fb9`. Counts of `breaking` in both bodies are 0.

Foundation titles in the window include `specs(exact): add TRON binding` (pull 2076, merged 2026-12-08T05:25:40Z), `Add scheme_exact_atto.md` (pull 715, merged 2026-12-08T12:05:33Z), `fix(near): evict expired settlement-cache entries (spec §10)` (pull 4342, merged 2026-12-07T21:40:27Z), and `docs: fix Bazaar MCP client configuration example` (pull 4642, merged 2026-12-09T10:24:00Z).

`GET https://api.github.com/repos/tempoxyz/mpp/pulls/1334` HTTP 200, `Date: Fri, 11 Dec 2026 14:24:41 GMT`, 17542 bytes, SHA-256 `263e46bfda2cb0beb996fd3c6883029ab1d98c0b343d9f3e384698c6f866f25d`. State `open`, `merged` false, `merged_at` null, `draft` false, `updated_at` `2026-12-03T21:55:50Z`, title `feat(directory): add SameDayDesk payment checks`, 1 comment, 2 commits, 1 changed file.

## Top 5 Wave 5 Move-37 Opportunities

1. **Ship a display-name sanitizer for the U+202A migration failure, and a scanner-reachable remote MCP.** Topic 1428978 is still a single post whose error is `author.display_name contains a control or unsupported formatting character (U+202A).` Topic 1429594, created 14:19Z today, is blocked with `Command MCP Server detected`. Topic 1429415 shows portal HTTP 200 plus `The latest scan did not complete` while no scan request hits the server. Topic 1429487 quotes `ChatGPT blocked this call before it reached your computer, so nothing has run.` The FAQ at 14:17Z still says retirement is scheduled. A converter that strips bidi controls before publish, emits a remote Streamable HTTP server, and sets `readOnlyHint` matches the strings captured today. The searches for `custom actions` and for `custom GPT MCP Actions` after Dec 10 returned 0 topics.

2. **Publish the first validation response against an empty registry, with an explicit tag list.** At 14:17:36Z the global body has `total_validators` 0, `total_validations` 0, `daily_validations` 0, and `average_validation_score` null. The validator leaderboard body is `total` 0. The contracts README still marks the Validation Registry section as under active update. The live feedback page already uses tag1 values outside the EIP suggested list, except `starred`. A validator should record `validationResponse` with a documented `tag`, and should keep feedback `tag1` / `tag2` in a separate field. The three leaderboard registration files already agree on `type` `https://eips.ethereum.org/EIPS/eip-8004#registration-v1` and disagree on service name case, A2A path, and OASF version spelling.

3. **Read `specVersion` `0.9` and `1.0`, and stop requiring entry `displayName`.** The spec site says release-candidate documents use `0.9` and that final v1.0 will use `1.0`. `discovery.md` examples are `1.0` and the file hash is `e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18`. The SEP markdown hash is `3e2c6d76ad23637b4b9fa248f7825c91e9d700477fc7a0921130d698210c125a` and does not contain `specVersion`. Pull 151, merged Dec 10, makes `displayName` optional and does not edit `specVersion`. The one JSON catalog in the 8-host Dec 11 sample, `botpatch.ai`, is `specVersion` `1.0` with `host.displayName`, an entry of `identifier` + `type` + `url`, and no entry `displayName`. Its server card omits `specVersion`. A reader that accepts both catalog versions and rejects `specVersion` on the server card matches this sample. A writer can keep emitting `0.9` while the spec site still calls `0.9` the release candidate.

4. **List skills with ClawHub category slugs and a 24-hour trending metric, and call Context7 without waiting on skills.sh.** Fourteen category slugs are live. Lifetime downloads and `skills-trending-v6` disagree: rank 1 on the 24-hour feed has 40 lifetime installs and 558 downloads in the window, while the downloads sort leader has 498409 downloads. Search score 6120 on slug `mcp` outranks score 4080 on a skill with 72525 downloads. skills.sh returned `authentication_required` on every leaderboard view. Context7 `/api/v2/libs/search` and `/api/v3/search` returned HTTP 200 with stars, `trustScore`, `benchmarkScore`, and snippet `rank`, and the React library `lastUpdateDate` is `2026-12-11T01:07:05.913Z`.

5. **Treat Dec 11 registry churn as the adoption feed, and leave the bazaar spec file on its current hash.** `coinbase/x402` has 0 window commits. `x402-foundation/x402` has 46 merges and the latest is `2026-12-10T20:47:33Z`. `bazaar.md` is 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`. `tempoxyz/mpp` pull 1334 is still `open` with `updated_at` `2026-12-03T21:55:50Z`. The official MCP registry added or touched 1711 latest versions today, 1167 of them https, 213 of those on `mcp.apify.com`. The public A2A agent list moved from total 2382 to 2383 during the scout and already has two Dec 11 `agent-card` rows on the newest page. Wave 5 indexing should follow `updated_since` and `createdAt`, and should keep a single host rule for the Apify remote pattern.

## Limits of this scout

`GET /api/v1/stats/feedbacks/tags` and `GET /api/v1/agents?sort_by=validation_score` produced 0 bytes, curl exit 28, and no `Date` header. The 8-host card sample is the first eight distinct https hosts in the registry walk, which is 8 of 884 hosts. `a2acards.com` catalog JSON was blocked by an interstitial HTTP 403, so that directory's card count is the agent card's own description and not a parsed catalog. GitHub `updated_at` on `x402-foundation/x402` is `2026-12-11T13:30:57Z` while `pushed_at` and the newest commit are both Dec 10. Query strings on 225 registry remotes are omitted from `evidence/mcp-dec11.json`.
