# Dec 11 wire scout

Read-only GET scout for Phase 2 Track 5a. Window `2026-12-11T10:46:37Z` through `2026-12-11T10:59:29Z`. Base `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`. Branch `research/dec11-gpt-action-wire-scout`.

`posted=false`. `pr_submitted=false`. `post_requests=0`. `paid=false`.

Every request sent `X-Pilot-QA: 1` and the probe identity `cursor-fleet-readonly/1.0 (contact@neomorphic.io)`. Payment header values, payee values, asset contract addresses, checkout URLs, forum handles, and agent registration ids are not in this folder. Query strings that embed sample addresses were dropped. Paths and amounts remain.

Help Center HTML byte length moved during the scout, so the quoted sentences are the evidence. Markdown and JSON documents below are cited with status, `Date`, byte length, and SHA-256 when the body was stable.

## Custom GPT retirement is still scheduled

At `Fri, 11 Dec 2026 10:59:29 GMT` both `https://help.openai.com/en/articles/20001519` and `https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq` returned HTTP 200. The visible line is "Updated: 8 days ago". The retirement sentence is still future tense:

> Custom GPTs are scheduled to retire on Dec 11, 2026.

FedRAMP workspaces and affected Enterprise workspaces with a qualifying, approved deferral have a retirement date of Feb 28, 2027. A deferral by itself does not preserve eligibility to create new GPTs. The same article dates the Enterprise creation cutoff: "Oct 26, 2026: New GPT creation ended for affected Enterprise workspaces, with the exception of FedRAMP workspaces."

Migration uses the latest published version. Drafts and unpublished edits do not transfer. After migration the original remains usable until retirement and becomes read-only. Custom actions do not transfer. "Features that depend on them will not work in the plugin until you set up a replacement." The FAQ says rebuilding the connection may require a custom MCP server.

`https://help.openai.com/en/articles/9442513-configuring-actions-in-gpts` returned HTTP 200 at the same `Date`, visible "Updated: 4 days ago".

- A GPT can use either apps or actions, but not both at the same time.
- Omitted `x-openai-isConsequential`: GET operations default to false and all other HTTP methods default to true. `true` removes Always allow. `false` offers Always allow.
- "If no domains are allowed, you cannot use actions."
- Actions are not available for Pro mode. The model selector shows only non-Pro models that support actions.
- API key auth can be Basic, Bearer, or a custom header. OAuth is the user-account option.
- The live page does not mention `oneOf`, `anyOf`, `allOf`, a 1 MB schema cap, or a 30 operation cap.

`https://help.openai.com/en/articles/8554407-gpts-in-chatgpt` returned HTTP 200, visible "Updated: yesterday", and repeats the apps-or-actions sentence. It uses "December 11" for the standard retirement date.

`https://developers.openai.com/api/docs/guides/custom-mcp-server` returned HTTP 200, `Date: Fri, 11 Dec 2026 10:58:10 GMT`, `text/markdown`, 7022 bytes, SHA-256 `cbfba73eda4418a3bc6c6fba9edab5ba3a0dab54a4133bae0d33fa30b68d34fe`. "Tools without this hint are treated as write actions."

Reviewed GitHub issue searches did not isolate a primary OpenAI issue or a concrete Dec 11 OpenAPI failure. The concrete reports are on the OpenAI Developer Community. Topic metadata is in `gpt-retirement.json`. Post bodies and handles are not stored.

| Topic | Last post (UTC) | Posts | Shape |
| --- | --- | --- | --- |
| [1424179](https://community.openai.com/t/custom-gpt-retirement-why-are-plus-subscribers-losing-existing-api-integration-capabilities/1424179) | 2026-12-02T21:49:58Z | 1 | Plus subscriber, read-only REST action, migration warning that action features will not work |
| [1403291](https://community.openai.com/t/custom-gpt-plugin-migration-removed-critical-action-integration-with-no-supported-credential-replacement/1403291) | 2026-11-18T15:04:51Z | 2 | Custom API-key header worked as an Action. Plugin creator has no owner secret field. Nov 18 reply says the auth blocker is still under review |
| [1425945](https://community.openai.com/t/skill-only-plugins-acceptance/1425945) | 2026-12-09T10:55:25Z | 5 | Upload message: skills-only plugins are not being accepted. Dec 8 reply cannot confirm whether that restriction is temporary |
| [1397897](https://community.openai.com/t/clarification-needed-custom-gpt-migration-path-for-personal-plus-accounts/1397897) | 2026-11-03T18:43:15Z | 6 | Actions do not migrate. Plan limits differ for Plus, Pro, Business, and Enterprise |
| [1399984](https://community.openai.com/t/openai-s-custom-gpt-plugin-migration-raises-access-concerns/1399984) | 2026-12-10T12:35:01Z | 115 | Still active on Dec 10. `print=true` returned HTTP 422. No Dec 11 post captured |
| [581015](https://community.openai.com/t/custom-gpts-action-openapi-3-0-specification-limited-support-oneof-anyof-allof/581015) | 2024-10-10T10:40:52Z | 8 | Historical `oneOf` / `anyOf` / `allOf` paste and execution failures |
| [934785](https://community.openai.com/t/actions-openapi-limitations/934785) | 2024-09-10 | 1 | Historical 1 MB and 30 operation claims. Not restated on the Dec 11 help page |

## Ten bug shapes for Track 1 and Track 4

1. **Actions do not transfer.** Dependent features will not work until a replacement exists. Track 1 must emit a new MCP server. Evidence: FAQ, HTTP 200, `2026-12-11T10:59:29Z`.
2. **Published snapshot, then read-only.** Drafts do not transfer. Convert the published version and warn on unpublished edits. Same FAQ fetch.
3. **Retirement is still the word "scheduled" at 10:59 UTC on Dec 11.** The visible updated line says 8 days ago. FedRAMP and an approved deferral use Feb 28, 2027 and do not keep new-GPT creation. Enterprise creation ended Oct 26, 2026, except FedRAMP. A TIL that claims a completed hard shutdown is wrong.
4. **Omitted `x-openai-isConsequential` is method-specific.** GET is false. Every other method is true. Map that onto `readOnlyHint` versus a confirmation hint. Do not collapse methods into one tool. Actions article, HTTP 200, `2026-12-11T10:59:29Z`.
5. **Custom-header API keys are not portable.** Basic, Bearer, and custom header are all legal Action auth. Topic 1403291: a custom header worked, and the plugin path has a bearer env var with no owner secret slot. Do not put a secret in the MCP URL. Last post `2026-11-18T15:04:51Z`.
6. **Plus has no private remote MCP replacement.** Topic 1424179, one post, `2026-12-02T21:49:58Z`. Topic 1397897, last post `2026-11-03T18:43:15Z`, separates Skills, full MCP, and Pro read/fetch.
7. **Apps and actions are exclusive.** Both the GPTs article and the actions article, HTTP 200, `2026-12-11T10:59:29Z`.
8. **A missing `readOnlyHint` is a write.** Custom MCP guide, HTTP 200, `2026-12-11T10:58:10Z`. Track 1 sets the hint on every tool.
9. **A skills-only upload can be rejected.** Topic 1425945, last post `2026-12-09T10:55:25Z`. A converter that emits instructions and no tools can hit this. The Dec 8 reply says ChatGPT supports skills-only plugins and cannot confirm whether the restriction is temporary.
10. **A valid schema can still be unable to run.** Zero allowlisted action domains, and Pro mode hides action-capable models. Actions article, HTTP 200, `2026-12-11T10:59:29Z`. `oneOf` / `anyOf` / `allOf` stay a labeled 2024 failure (last post `2024-10-10`). Track 1 should reject or flatten composition with an explicit error. The 1 MB and 30 operation caps are not Dec 11 facts.

## Canonical server cards are still absent

At `Fri, 11 Dec 2026 10:57:07 GMT`, `<mcp-url>/server-card` and `/.well-known/ai-catalog.json` were HTTP 404 on all five hosts. Legacy `/.well-known/mcp/server-card.json` was HTTP 200 on all five, media type `application/mcp-server-card+json`, schema `https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json`. The unsuffixed `/.well-known/mcp/server-card` was 404. That is the Track 2 wire gap: the legacy alias is serving the final media type, and the canonical path is absent.

| Host | Legacy card | Remote | Versions |
| --- | --- | --- | --- |
| neomorphic.io | `io.github.epistemedeus/neomorphic-commons` 1.0.0 | `https://api.neomorphic.io/commons/mcp` | field omitted |
| api.neomorphic.io | same name and remote | same | field omitted |
| samedaydesk.com | `samedaydesk-agent-tools` 1.2.0 | `https://samedaydesk.com/mcp` | 2025-11-25, 2025-06-18, 2025-03-26, 2024-11-05 |
| agents.samedaydesk.com | `io.github.epistemedeus/x402-data-gateway` 1.23.55 | `https://agents.samedaydesk.com/mcp` | 2026-07-28, 2025-11-25, 2025-06-18, 2025-03-26, 2024-11-05, 2024-10-07 |
| ein.llc | `io.github.epistemedeus/ein-llc` 2026.12.3 | `https://ein.llc/mcp` | 2025-11-25, 2025-06-18, 2025-03-26 |

`https://neomorphic.io/mcp` was HTTP 301 to `https://neomorphic.io/docs/` at `Fri, 11 Dec 2026 10:46:37 GMT`. `https://api.neomorphic.io/` and `https://api.neomorphic.io/mcp` were HTTP 404 JSON `{ok:false, error:not_found, next:https://neomorphic.io/start.md}` at `10:57:07 GMT` and `10:57:08 GMT`. Apex 404 is still true.

`https://api.neomorphic.io/commons/mcp` without an event-stream Accept was HTTP 406 at `10:46:38 GMT`. A follow-up with `Accept: text/event-stream` and `MCP-Protocol-Version: 2025-11-25` returned curl exit 28 and 0 bytes inside an 8 second cap. That follow-up is not a protocol verdict.

`https://agents.samedaydesk.com/mcp` GET was HTTP 200 `application/json` at `Fri, 11 Dec 2026 10:58:47 GMT`, and `Access-Control-Expose-Headers` already names `PAYMENT-REQUIRED` on that 200. `https://ein.llc/mcp` GET was HTTP 405 `application/problem+json`, `Allow: POST`, same `Date`.

## Lab index is live and frozen on Dec 3

`GET https://api.neomorphic.io/api/lab/v1/conformance-index` HTTP 200, `Date: Fri, 11 Dec 2026 10:46:38 GMT`, 28254 bytes. Schema `neomorphic.lab.conformance-index.v1`, artifact `2026-12-03-v4`, `generatedAt` `2026-12-03T08:46:20Z`, `indexDate` `2026-12-03`, 386 entries. Delta: before 254, after 386, added 132, baseline date 2026-12-03. `bazaarHeaderReady`: http402 133, ready 127, not ready 6, percent 95.5. Contact `contact@neomorphic.io`.

`GET https://api.neomorphic.io/api/lab/v1/doctor` HTTP 200, `Date: Fri, 11 Dec 2026 10:57:07 GMT`, mounted true, schema `neomorphic.lab.experiment-endpoint.v1`, experiment status `building`, `nextReviewAt` `2026-12-05T18:00:00Z`. That review time is already past.

## HTTP 402 headers stay inside the pass band

Five unpaid GETs on `agents.samedaydesk.com` returned HTTP 402 at `Fri, 11 Dec 2026 10:46:39 GMT`. The same value lengths were still true at `Fri, 11 Dec 2026 10:55:52 GMT`. SHA-256 of the header value changed between those minutes, so the header carries a varying field. Lengths are the stable measurement.

The header value is base64 JSON (prefix `eyJ4NDAyVmVy`). A raw JSON parse of the header fails. After decode: `x402Version` 2, `extensions.bazaar` present, accepts length 1, scheme `exact`, network `eip155:8453`, asset name "USD Coin", `maxTimeoutSeconds` 300. Extension keys: `bazaar`, `builder-code`, `offer-receipt`, `payment-identifier`. The JSON body also has `extensions.bazaar`. Header accept extra keys are `name` and `version`. The body extra also has `serviceName` `SameDayDesk` and five tags. Payee and asset fields are present. Values were not stored.

`Access-Control-Expose-Headers` on all five: `PAYMENT-REQUIRED, PAYMENT-RESPONSE, X-PAYMENT-RESPONSE, WWW-Authenticate, Payment-Receipt`. `Access-Control-Allow-Origin: *`.

Value bytes are the field value after the colon and one leading space. Field-line bytes are value bytes plus 20, including CRLF. Header-block bytes are from the 10:46:39 GMT dump. Pass is value bytes at or under 6500. Every route passed. Every header block is under 8192.

| Route | Value | Line | Block | Atomic | Error key | Schema query properties | Example query keys |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/commerce/payment-offer-preflight` | 4720 | 4740 | 6270 | 5000 | yes | url | url |
| `/commerce/seller-integrity-audit` | 4924 | 4944 | 6437 | 10000 | no | method, origin, referral, requireBazaar, requiredPaths, route | origin, route |
| `/commerce/contract-qualified-search` | 4912 | 4932 | 6433 | 10000 | yes | limit, maxPriceDisplayUnits, query, requiredPaths | query, requiredPaths |
| `/chain/transaction-receipt` | 4880 | 4900 | 6388 | 2000 | yes | network, transactionHash | transactionHash |
| `/distribution/agent-surface-budget-audit` | 4608 | 4628 | 6142 | 10000 | yes | origin | origin |

The agent-surface 402 schema lists `origin` only. The same route's resource on `/.well-known/x402` still carries six query names: `mcpBudgetBytes`, `mcpPath`, `openApiBudgetBytes`, `openApiPath`, `origin`, `surfaceMode`. Contract search and seller audit also advertise schema properties that the example object omits. Receipt example omits `network`.

`https://neomorphic.io/.well-known/x402` was HTTP 200, version 1, resources length 0, at `10:46:37 GMT`. There is no production 402 on that apex on which to observe a missing bazaar extension.

## Who owns which catalog

`samedaydesk.com` is the apex product host. It serves MCP `samedaydesk-agent-tools`, `llms.txt`, `billing.md`, `skill.md`, `openapi.json`, and the agent card. `/.well-known/x402` and `/pricing` were HTTP 404 at `10:46:38 GMT`. The agent card `documentationUrl` points at `https://agents.samedaydesk.com/openapi.json`.

USD offers from the agent card `x-offers`, also written as "NNN USD" on `llms.txt` and `billing.md`:

| Offer | Cents | Path |
| --- | --- | --- |
| agent_workflow | 14900 | `/checkout?offer=agent_workflow` |
| agent_front_door | 24900 | `/care/buy?offer=agent_front_door` |
| agent_mcp_server | 34900 | `/checkout?offer=agent_mcp_server` |
| machine_payment_route | 49900 | `/care/buy?offer=machine_payment_route` |
| agent_storefront | 99900 | `/care/buy?offer=agent_storefront` |
| keep_it_working | 10000 per month | `/care/buy?offer=keep_it_working` |
| seller_conformance_report | 49000 | `/x402/seller-conformance` |

`skill.md` also names a 39 USD Fix Pack. The checkout URL on that line was not stored.

`agents.samedaydesk.com` is the x402 data gateway. `GET /.well-known/x402` at `2026-12-11T10:56:40Z` returned `x402Version` 2 and 27 items. `lastUpdated` unix `1796986600` converts to `2026-12-11T10:56:40Z`, the same second as the fetch. It is a request-time stamp. `/api/actions` has 25 paid actions whose `priceUsdc` and `priceAtomicUsdc` match the manifest, plus two free recipes: `POST /recipes/page-change` and `GET /recipes/careers-board-cold`, both `charged` false. Two manifest routes are outside the 25 actions: `GET /commerce/ein-intake-precheck` at 1000 atomic units, and `GET /gateway/commerce/payment-offer-preflight` at 5000. `/pricing` and `/billing.md` are HTTP 404 and point at `/.well-known/x402`.

USDC prices and USD tiers are different catalogs. `ein.llc` is a separate formation product. Its public prose is not a SameDayDesk price list. `ein.llc/pricing` returned HTTP 200 HTML at `10:46:38 GMT` and is not folded into the offer table.

## Protocol registries

### ERC-8004

Validators stayed 0. Validations stayed 0. Agent and feedback totals are higher than the Dec 4 figures the index still cites (about 2,568,742 agents, 4,842,391 feedbacks, 0 validators).

| When (UTC) | Endpoint | Agents | Feedbacks | Users | Validators |
| --- | --- | --- | --- | --- | --- |
| 2026-12-11T10:46:39Z | `api.8004scan.io` `/api/v1/stats/global` HTTP 200, 20997 bytes | 2590297 | 5593102 | 3696400 | 0 |
| 2026-12-11T10:50:18Z | `8004scan.io` `/api/v1/public/stats` HTTP 200 | 2590303 | 5593102 | 3696408 | 0 |
| 2026-12-11T10:56:17Z | both endpoints, HTTP 200 | 2590317 | 5593104 | 3696425 | 0 |

The two endpoints disagreed by a few agents at 10:46 and matched at 10:56. `www.8004scan.io` on that path was HTTP 308 at `10:46:39 GMT`. Global chain stats at 10:46: 60 chains, chain agent sum 2,574,112, protocol distribution a2a 1,707,902, mcp 56,596, unknown 825,799.

### Tempo MPP

`GET https://mpp.dev/api/services` HTTP 200, `Date: Fri, 11 Dec 2026 10:58:04 GMT`, 591738 bytes, SHA-256 `80993d7c3c67d9b5f8f0376dba23698652c5f57ea9565ec87730cdc5fee148a0`. Parsed at 10:46: version 1, 141 services, 0 dated rows, no SameDayDesk, neomorphic, or ein brand hit. Dec 4 baseline was 144 services, 595961 bytes, SHA-256 `d763c3dd33f45c280298eabc6b4f9a9470ef94a18404cff18a17f9412218f0ea`.

`https://github.com/tempoxyz/mpp/pull/1334` via the pulls API, HTTP 200, `Date: Fri, 11 Dec 2026 10:56:17 GMT`. State open, draft false, merged false, title "feat(directory): add SameDayDesk payment checks", comments 1, created `2026-12-03T20:12:50Z`, updated `2026-12-03T21:55:50Z`, `closed_at` null. No Dec 11 movement. The pull request body was not copied. SameDayDesk is absent from the live catalog, which matches an unmerged directory pull request.

### Official MCP Registry

`GET https://registry.modelcontextprotocol.io/v0.1/servers?limit=1&version=latest` HTTP 200, `Date: Fri, 11 Dec 2026 10:46:39 GMT`. `metadata.count` is 1 and a next cursor is present. Count is the page length.

`updated_since=2026-12-10T00:00:00Z&version=latest&limit=100` at the same `Date`: 100 rows, 29 stamped 2026-12-11, 70 stamped 2026-12-10, next cursor present. A four-page walk in this scout (400 rows) counted 89 stamped Dec 11 and 311 stamped Dec 10, cursor still present, pilot namespace hits 0. That is a lower bound. The Dec 10 full-walk total of 82,270 was not recounted.

`updated_since=2026-12-11T00:00:00Z&version=latest&limit=10` HTTP 200, `Date: Fri, 11 Dec 2026 10:57:29 GMT`, 10 rows, all stamped Dec 11, next cursor present. Sample: `ag.rainbow/swap` 1.0.0 at `2026-12-11T06:38:14Z`, `ai.agilex.service/docs` 1.11.0 at `10:10:27Z`, `ai.aistlabs/aistlabs` 1.88.0 at `10:45:45Z`, `ai.anywhereintelligence/switchboard` 1.1.128 at `10:47:32Z`, `ai.azwell.apps.cytric/cytrix` 1.2.0 at `06:46:13Z`, `ai.botpatch/issues` 0.3.0 at `02:11:34Z`, `ai.cappz/cappz-market` 16.10.3 at `03:59:12Z`, `ai.confs/confs-ai` 1.3.0 at `08:42:44Z`.

### Coinbase Bazaar

`GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/search?query=samedaydesk.com` HTTP 200 at `10:46:39 GMT` and again at `10:56:17 GMT`. `partialResults` false, `searchMethod` hybrid, `x402Version` 2, 5 resources. The Dec 10 audit had 4. The added path is `/read`. `last_updated_min` `2026-12-04T03:01:56.554Z`, `last_updated_max` `2026-12-10T13:42:20.37Z`. The fifth row was indexed on Dec 10, after the Dec 10 11:11Z probe, and it is not a Dec 11 index event. The other four paths are `/chain/transaction-receipt`, `/commerce/payment-offer-preflight`, `/distribution/agent-surface-budget-audit`, and `/commerce/contract-qualified-search`.

Searches for `neomorphic.io` and `ein.llc` returned HTTP 200, 0 resources, `partialResults` false, at `10:46:39 GMT`.

`GET https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?limit=1` ignored `limit=1`. Pagination was limit 20, offset 0, total 48528 on the first read and total 48532 at `Fri, 11 Dec 2026 10:56:18 GMT`, `x402Version` 2. No Dec 10 global total was stored, so there is no whole-catalog delta versus Dec 10.

`https://docs.cdp.coinbase.com/x402/seller/get-discovered.md` HTTP 200, `10:57:38 GMT`, 21350 bytes, SHA-256 `d86f15e66859132acdeb225fdb5a36e159f6b3d376143a98d01902e624590fb9`. Dec 10 was 20969 bytes, SHA-256 `99a1952e9da6b848f948b7cfff4a739b136456aa2e9320454682a4ed0c287c81`. Word counts on the new body: `evict` 0, `breaking` 0. The byte change is not a named breaking rule.

`https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md` HTTP 200, `10:57:52 GMT`, 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`. Unchanged versus Dec 10.

`https://modelcontextprotocol.io/seps/2127-mcp-server-cards` HTTP 200, `10:57:37 GMT`, 18365 bytes, SHA-256 `3e2c6d76ad23637b4b9fa248f7825c91e9d700477fc7a0921130d698210c125a`. Dec 10 was 17982 bytes, SHA-256 `7540635a67f15c381eaafe93bc22a500b15126bcedd539428c0ac5839fb14d21`. Needles: `/.well-known/ai-catalog.json` 2, `/server-card` 2, `server-card.json` 0, `deprecated` 0, `application/mcp-server-card+json` 0. The single "breaking" hit is the generic sentence that breaking changes require a new extension identifier.

`https://raw.githubusercontent.com/modelcontextprotocol/ext-server-card/main/docs/discovery.md` HTTP 200, `10:57:52 GMT`, 13590 bytes, SHA-256 `e402dc9cf1247766fbc6988418ba5fdd558dbda9c84e9e007277cbb78b159f18`. Unchanged versus Dec 10.

## What this scout does not claim

The FAQ has not described a completed deletion. Actions remain documented for unmigrated GPTs. `lastUpdated` on the gateway x402 manifest is the request clock. USD tiers and USDC amounts stay in separate catalogs. The 1 MB and 30 operation limits stay 2024 community claims. GitHub issue search did not supply a Dec 11 OpenAPI incident. The MCP registry Dec 11 count is a lower bound, not a new census of 82,270.
