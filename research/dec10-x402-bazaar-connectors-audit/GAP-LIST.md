# Gap list: Bazaar and Connector Engineer

Contact: contact@neomorphic.io. Receipt: `receipts/live-probe.json`. Probe window: 2026-12-10T11:10:48Z through 2026-12-10T11:11:10Z. Base commit on `origin/main`: `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`. `paid` is false. `proxy_tool_call_sent` is false. `tools/call` was sent only for `search_resources` once and `validate_endpoint` six times. This probe is a synthetic read. It is not a demand count and not a revenue count. pr_submitted is false.

Evidence classes used below: LIVE, FILE_ON_MAIN, PR-FILE, ADMIT-ONLY, source_claim, DEMAND, and insufficient-evidence. PR-FILE: none. This packet does not read a pull request diff. ADMIT-ONLY: none. No private admission was collected.

## Requirements read in this run

DEMAND, Claude directory submission. `https://claude.com/docs/connectors/building/submission.md` returned HTTP 200, 14747 bytes, SHA-256 `028d507238030a2b4dd8909d726d44a8e31cf9b59d8eebc7382f8f830ed25feb`. The page says every tool has a `title` and a `readOnlyHint` or `destructiveHint` annotation, and that authentication is OAuth 2.0 when tools act on a user's account, or no authentication for public data.

DEMAND, Claude review. `https://claude.com/docs/connectors/building/review-criteria.md` returned HTTP 200, 7823 bytes, SHA-256 `613f3e371eea3d1cb8bee974955950bcbcf4d7f560792270dae50d82073b086a`. It says `readOnlyHint: true` for read-only tools and `destructiveHint: true` for tools that modify or delete data. A tool that accepts both safe methods (GET, HEAD, OPTIONS) and unsafe methods (POST, PUT, PATCH, DELETE) is rejected. Connectors that transfer money, cryptocurrency, or other financial assets are not accepted. Descriptions that instruct Claude how to behave are rejected.

DEMAND, Claude transport and auth wording. `https://claude.com/docs/connectors/building.md` returned HTTP 200, 11240 bytes, SHA-256 `dc4a85a05a44b7fbd6c1025a2af11c5cab49539766931d324da5f835b92b62bb`. It says to use Streamable HTTP. It says Claude follows the 2025-03-26, 2025-06-18, and 2025-11-25 authorization specifications. The same page says the sign-in option is OAuth 2.0, a static header, or no authentication. `https://claude.com/docs/connectors/building/authentication.md` returned HTTP 200, 30470 bytes, SHA-256 `2d13059ab6bd2e2c3e5ceee5242f7d48bd40e0016f1eeada141941a3fce76650`. Its OAuth 2.1 hit is the refresh-token sentence that adopts the MCP spec's OAuth 2.1 rule for public clients. The directory prose and the MCP spec do not use the same version number.

DEMAND, MCP authorization. `https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization` returned HTTP 200, 41747 bytes, SHA-256 `4031a71ca3c9b1e7bb5dd44f85550896959aada264b0bba114e8fcd2e48223b8`. When authorization is implemented, the mechanism is based on OAuth 2.1. Authorization is optional.

DEMAND, Streamable HTTP GET. `https://modelcontextprotocol.io/specification/2025-06-18/basic/transports` returned HTTP 200, 14370 bytes, SHA-256 `bf1d9cfa403774002f8af9d84838c954b67825d130b52d44daf2e86b813922bc`. The fetched text says the server returns `text/event-stream` for the standalone GET, or else HTTP 405 Method Not Allowed.

DEMAND, bazaar extension. `https://raw.githubusercontent.com/x402-foundation/x402/main/specs/extensions/bazaar.md` returned HTTP 200, 25617 bytes, SHA-256 `fcf59ba0cbffcd2760019333cfd0b5a40ce5a43452bd337a39d68715dccdb373`. `info.input` is `http` or `mcp`. MCP input requires `toolName` and `inputSchema`. The catalog identity for an MCP tool is the pair (`resource.url`, `input.toolName`). `schema` uses JSON Schema draft 2020-12. `serviceName` is at most 32 printable ASCII characters. `tags` has at most 5 entries, each at most 32 printable ASCII characters.

DEMAND, CDP discovery MCP. `https://docs.cdp.coinbase.com/x402/buyer/mcp-payments.md` returned HTTP 200, 8058 bytes, SHA-256 `ba589a8cfa63a76ba9bd662df799f8893158443daa710c201153008c4c8b7bb5`. The document names `search_resources`, `proxy_tool_call`, and `validate_endpoint`. `validate_endpoint` is read-only and makes no payment. The `proxy_tool_call` sentence says that if the resource requires payment, the tool returns a payment-required result, and that only `proxy_tool_call` against a paid resource triggers a payment. Seller indexing rules are in `https://docs.cdp.coinbase.com/x402/seller/get-discovered.md`, HTTP 200, 20969 bytes, SHA-256 `99a1952e9da6b848f948b7cfff4a739b136456aa2e9320454682a4ed0c287c81`. Indexing follows a settled CDP Facilitator payment. This run did not settle one.

## What already matches

LIVE. The discovery MCP at `https://api.cdp.coinbase.com/platform/v2/x402/discovery/mcp` accepted `initialize` for protocol `2025-11-25`, returned `serverInfo.name` `x402-discovery`, and returned three tools: `proxy_tool_call`, `search_resources`, and `validate_endpoint`. POST responses were `application/json`. GET, HEAD, and an `Accept: text/event-stream` GET each returned HTTP 405 with `Allow: POST`. No `Mcp-Session-Id` and no `WWW-Authenticate` were present. That GET 405 matches the transport sentence above. `notifications/initialized` returned HTTP 202. `tools/list` had no `nextCursor`.

LIVE. `search_resources` with `urlSubstring` `ein.llc` and `limit` 5 returned HTTP 200. `partialResults` was false and `searchMethod` was `text`. `validate_endpoint` on `https://agents.samedaydesk.com/chain/transaction-receipt` with method GET returned `valid` true, `indexed` true, `returns402` true, `hasBazaarExtension` true, `x402Version` 2, and `simulate_outcome` `accepted`. The required bazaar checks on that call passed, including `bazaar.schema` and the advisory output example.

LIVE. Unpaid GET of these four URLs returned HTTP 402, a `PAYMENT-REQUIRED` header, and `extensions.bazaar` with `$schema` `https://json-schema.org/draft/2020-12/schema`, `input.type` `http`, `input.method` `GET`, and `schema.required` including `input`. `Access-Control-Expose-Headers` on each response names `PAYMENT-REQUIRED`. `Access-Control-Allow-Origin` is `*`. Header value lengths were 4880, 4912, 4720, and 4608 bytes. Catalog `serviceName` is `SameDayDesk`. Each of the four catalog rows has 5 tags. Those strings fit the bazaar caps of 32 characters and 5 tags. Amounts, assets, and payees were not copied.

LIVE. `https://ein.llc/mcp` also negotiated `2025-11-25`, returned 11 tools, and answered GET with HTTP 405 `application/problem+json`. The problem title is `Method Not Allowed` and the detail says to POST `initialize` and then use `tools/list`. The 11 names in that 405 body match `tools/list`. `https://ein.llc/llms.txt` (HTTP 200, SHA-256 `4ec3975359147e5fa5302e1f90e83659a396d0ae2f4fe037ba3b5184a2d89fbd`) calls that URL Streamable HTTP. source_claim matches this GET 405 plus the successful POST.

LIVE. Tool names observed on every server are at most 34 characters. The Claude review page's 64-character name cap is met by the names themselves. This run did not load an Antigravity host, so a host prefix is not re-measured.

LIVE and FILE_ON_MAIN. `https://neomorphic.io/commons/units.json` returned HTTP 200, 1198203 bytes, SHA-256 `62d7e8d1b6faaee98714bc387ed49961b6fc20995be249841abc8f586d3e9af3`, with 330 records. That SHA-256 and the count 330 are the figures already written in `research/commons-batch-19/BATCH-19-REPORT.md` on `origin/main`.

## Exact gaps

### G1. Discovery MCP tools have titles and no hints

Evidence class: LIVE

LIVE. All three discovery tools have a `title` and an empty `annotation_keys` list. `readOnlyHint` and `destructiveHint` are absent, not false. `search_resources` is titled `Search x402 Tools`. `validate_endpoint` is titled `Validate x402 Endpoint`. `proxy_tool_call` is titled `Execute x402 Tool`.

DEMAND. The submission page says the portal flags tools that are missing `readOnlyHint` or `destructiveHint`.

Engineer change: a Connector listing of this URL needs those hints on every tool before submission. `search_resources` and `validate_endpoint` are the read-only pair. `proxy_tool_call` is the separate invoke tool.

### G2. Discovery tool text instructs the client

Evidence class: LIVE

LIVE. The `search_resources` description begins `STEP 1` and contains `IMPORTANT`. Its tool result `nextStep` says `IMPORTANT: Do NOT call the returned tools directly` and names `proxy_tool_call`. The `proxy_tool_call` description begins `STEP 2` and says it is the only way to call tools returned by search.

DEMAND. The review page rejects tool text that tells Claude how to behave.

Engineer change: if this server is submitted, replace the step instructions with a description of the action and leave routing to the client.

### G3. proxy_tool_call is a payment invoke tool

Evidence class: LIVE

LIVE. The tool is present and was not called. The buyer document whose SHA-256 is `ba589a8cfa63a76ba9bd662df799f8893158443daa710c201153008c4c8b7bb5` says that if the resource requires payment, `proxy_tool_call` returns a payment-required result, and that only that tool against a paid resource triggers a payment.

DEMAND. The review page says connectors that transfer cryptocurrency or other financial assets are not accepted.

Engineer change: do not submit `https://api.cdp.coinbase.com/platform/v2/x402/discovery/mcp` to the Claude directory while `proxy_tool_call` remains a listed tool. A read-only directory connector would expose `search_resources` and `validate_endpoint` only, on a different server.

### G4. The hosted validator has no MCP tool name

Evidence class: LIVE

LIVE. `validate_endpoint` `inputSchema` properties are `method` and `url`. `required` is `url`. There is no `toolName` field. GET validation of `https://ein.llc/mcp` reported status 405, `valid` false, `returns402` false, and `hasBazaarExtension` false. The same GET shape failed for `https://samedaydesk.com/mcp` (status 200), `https://api.neomorphic.io/commons/mcp` (status 406), and `https://api.neomorphic.io/api/lab/v1/doctor` (status 200). `https://ein.llc/skill.md` failed `returns_402` with status 200.

DEMAND. The bazaar spec identifies an MCP resource by (`resource.url`, `toolName`), not by the server URL alone.

Engineer change: a GET of the MCP URL is not an MCP-tool bazaar record. Index MCP tools with `input.type` `mcp`, `toolName`, `inputSchema`, and an example that elicits a payment challenge. Do not treat a failed GET validation of `/mcp` as a test of those tools. This run did not send `tools/call` to the merchant servers.

### G5. ein.llc and neomorphic.io are absent from these searches

Evidence class: LIVE

LIVE. These searches returned `resource_count` 0 and `partialResults` false:

- `urlSubstring=ein.llc`
- `urlSubstring=neomorphic.io`
- `urlSubstring=api.neomorphic.io`
- `type=mcp&urlSubstring=ein.llc`
- `type=mcp&urlSubstring=neomorphic.io`

The HTTP catalog page `type=http&limit=20&offset=0` reported `pagination.total` 48058. The MCP catalog page `type=mcp&limit=20&offset=0` reported `pagination.total` 202. None of the 20 rows on either page used `ein.llc`, `samedaydesk.com`, or `neomorphic.io`. Those pages are not a walk of either total.

DEMAND. The seller document says a route is indexed after a settled CDP Facilitator payment that carries bazaar metadata. This run did not settle a payment, so it does not show why the count is 0.

Engineer change: bazaar listing for ein.llc and for neomorphic.io still requires a public HTTPS route that returns 402 with `extensions.bazaar`, then one settled CDP payment. The current MCP URLs do not satisfy the GET validator.

### G6. SameDayDesk search returned four HTTP routes, not the MCP server

Evidence class: LIVE

LIVE. `urlSubstring=samedaydesk.com`, `urlSubstring=agents.samedaydesk.com`, and `type=mcp&urlSubstring=samedaydesk.com` each returned `resource_count` 4, `partialResults` false, and row type `http` on every row. The four resource URLs are:

- `https://agents.samedaydesk.com/chain/transaction-receipt`
- `https://agents.samedaydesk.com/commerce/payment-offer-preflight`
- `https://agents.samedaydesk.com/distribution/agent-surface-budget-audit`
- `https://agents.samedaydesk.com/commerce/contract-qualified-search`

`https://agents.samedaydesk.com/mcp` is not one of them. Adding `type=mcp` to the query string did not produce a row whose type was `mcp`.

Engineer change: HTTP route discovery and MCP connector discovery are different listings. The MCP server still needs its own bazaar records if the goal is discovery of tool names.

### G7. Catalog rows and live 402 bodies disagree

Evidence class: LIVE

LIVE. Unpaid GET 402 `query_param_keys` and `output_keys` compared with the search row for the same resource:

| Resource | Search `query_param_keys` | Live 402 `query_param_keys` | Search `output_keys` | Live 402 `output_keys` | Search `lastUpdated` |
| --- | --- | --- | --- | --- | --- |
| transaction-receipt | transactionHash | network, transactionHash | example, format, type | example, type | 2026-12-08T06:30:52.533Z |
| payment-offer-preflight | url | url | example, format, type | example, type | 2026-12-05T11:07:37.103Z |
| agent-surface-budget-audit | origin | mcpBudgetBytes, mcpPath, openApiBudgetBytes, openApiPath, origin, surfaceMode | example, format, type | example, type | 2026-12-04T03:02:48.894Z |
| contract-qualified-search | query, requiredPaths | limit, maxPriceDisplayUnits, query, requiredPaths | type | example, type | 2026-12-04T03:01:56.554Z |

The agent-surface 402 content type was `application/problem+json`. The other three were `application/json`. All four still carried bazaar and `PAYMENT-REQUIRED`. Search rows also contain quality keys `l30DaysTotalCalls`, `l30DaysUniquePayers`, and `lastCalledAt`. Those numbers were not copied. They are not a demand count and not a revenue count.

Engineer change: rebuild the indexed input from the current 402 body. The agent-surface and contract-qualified search rows are missing query fields that the live 402 declares. The contract-qualified search row has no output example key while the live 402 has one. `lastUpdated` on the search row is the catalog field, not a commit date.

### G8. Origin x402 document lists 27 URLs; search returned 4

Evidence class: LIVE

LIVE. `https://agents.samedaydesk.com/.well-known/x402` returned HTTP 200, 27 items, SHA-256 `6875548402dfd49702536b411defa408dba627e01029156ca29c74d15c03a86f`. The list includes the four indexed paths plus further paths such as `/extract`, `/read`, `/scan`, `/enrich`, `/defi/morpho-position`, `/commerce/seller-integrity-audit`, and `/commerce/ein-intake-precheck`. The `urlSubstring=agents.samedaydesk.com` search did not include those other paths, and `partialResults` was false.

Engineer change: treat the well-known file as the origin's own list and the CDP search as the indexed subset. The 23 paths that the search did not return are not in that search response. This audit did not unpaid-GET every one of the 27.

### G9. Two SameDayDesk MCP servers are both public

Evidence class: FILE_ON_MAIN

FILE_ON_MAIN. At `1ba0c16ead06fa4b1686c1fe0a0a08e751bf734a`, `.mcp.json` points `samedaydesk` at `https://samedaydesk.com/mcp`. `plugins/samedaydesk-antigravity/mcp_config.json` and `experiments/distribution-activation-v1/pilot-manifests/samedaydesk-server.json` point at `https://agents.samedaydesk.com/mcp`.

LIVE. `https://samedaydesk.com/mcp` negotiated `2025-11-25`, `serverInfo.name` `samedaydesk-agent-tools`, version `1.2.0`, and 7 tools. GET returned HTTP 200 `text/plain` whose excerpt says `Streamable HTTP` and lists 7 tools. The same 200 `text/plain` came back for `Accept: text/event-stream`.

LIVE. `https://agents.samedaydesk.com/mcp` negotiated `2025-11-25`, `serverInfo.name` `x402-data-gateway`, version `1.23.55`, and 30 tools. POST `tools/list` was `text/event-stream`. GET, including `Accept: text/event-stream`, was HTTP 200 `application/json`, not an SSE stream and not 405.

DEMAND. The transport page allows SSE or HTTP 405 for the standalone GET.

Engineer change: pick one URL for a Claude connector. `samedaydesk.com/mcp` is the 7-tool server. `agents.samedaydesk.com/mcp` is the 30-tool server. Both GET responses miss the SSE-or-405 rule. `ein.llc/mcp` and the CDP discovery MCP already return 405 with `Allow: POST`.

### G10. samedaydesk.com/mcp marks a paid tool read-only

Evidence class: LIVE

LIVE. Six of the seven tools have `title`, `readOnlyHint` true, and `destructiveHint` false. `generate_complete_fix_pack` also has `readOnlyHint` true, and its description begins `PAID.` No `_meta` payment flag was present on that tool. `plan_taskmarket_delegation` has `readOnlyHint` true and input properties that include `max_spend_usdc`, `reward_usdc`, and `token_address`. This run did not call either tool.

DEMAND. `readOnlyHint: true` is for read-only tools. A paid generation is not that hint. The financial-asset rule is a directory rejection if the connector itself transfers assets. This run did not observe a transfer.

Engineer change: set `readOnlyHint` false on `generate_complete_fix_pack` if calling it charges, and do not describe it as safe for confirmation-free use. Confirm whether `plan_taskmarket_delegation` only plans or also creates a paid task before leaving `readOnlyHint` true.

### G11. agents.samedaydesk.com/mcp hints fight the tool text

Evidence class: LIVE

LIVE. `tools/list` returned 30 tools and no `nextCursor`. Twenty-five tools have `_meta.x402.paymentRequired` true, `readOnlyHint` false, and `destructiveHint` true. That set includes tools whose descriptions say read, inspect, extract, or audit, including `read`, `extract`, `transaction_receipt`, and `payment_offer_preflight`. `agent_discoverability_audit` and `seller_integrity_audit` have `method` enum `GET` and `POST`. `trial_read`, `report_caller_result`, and `recover_paid_result` have both hints false, with `_meta.samedaydesk.paymentRequired` false. `page_change` and `careers_board_cold` have `readOnlyHint` true and the samedaydesk payment flag false. The word `paid` inside the `page_change` description is in the sentence that says it is not a paid SKU.

DEMAND. Read-only tools use `readOnlyHint: true`. Tools that modify or delete use `destructiveHint: true`. A single tool whose method enum includes GET and POST is rejected. A connector that transfers cryptocurrency is not accepted. Twenty-five tools advertise an x402 payment flag. This run did not call them and did not observe a transfer.

Engineer change: split `agent_discoverability_audit` and `seller_integrity_audit` so one tool cannot take both GET and POST. Mark read and inspect tools `readOnlyHint` true when they do not modify seller or buyer state. Mark `trial_read` and `recover_paid_result` `readOnlyHint` true. Mark `report_caller_result` `destructiveHint` true if it stores a report. Keep the 25 payment-backed tools off a Claude directory submission, or submit a separate server that does not take payment.

### G12. ein.llc/mcp leaves three tools with both hints false and uses no OAuth

Evidence class: LIVE

LIVE. Eight tools have `readOnlyHint` true and `destructiveHint` false. `assess_formation`, `prepare_application`, and `open_paid_intake` have both hints false. Their descriptions say they store an assessment, store a provisional application, or return a payment link. `get_application_status` requires `applicationId` and `AgentGrant`. `initialize` returned HTTP 200 with no `WWW-Authenticate`. Instructions are 431 characters and begin `Form a US company in any state with an EIN` and include a price statement. `serverInfo.name` is `io.github.epistemedeus/ein-llc`, version `2026.12.3`.

LIVE. These URLs returned HTTP 404: `/.well-known/oauth-protected-resource`, `/.well-known/oauth-protected-resource/mcp`, `/.well-known/oauth-authorization-server`, and `/.well-known/openid-configuration`.

DEMAND. Both-false does not satisfy `readOnlyHint: true` or `destructiveHint: true`. Tools that act on a user's account are the OAuth case in the submission page. The no-auth case is for public data. The MCP authorization spec's OAuth 2.1 rule applies when authorization is implemented. This server did not challenge with OAuth.

Engineer change: set `destructiveHint` true on the three tools that store or open a paid intake, or split a read-only quote from the write. For a directory submission that reads an owner application, add OAuth 2.1 protected-resource metadata rather than a grant argument on an open server. A public no-auth listing should omit owner-scoped tools.

### G13. commons MCP is no-auth, and one tool has both hints false

Evidence class: LIVE

LIVE. `https://api.neomorphic.io/commons/mcp` negotiated `2025-11-25`, `serverInfo.name` `io.github.epistemedeus/neomorphic-commons`, version `1.0.0`, and 5 tools. `commons.search`, `commons.diagnose`, `commons.ask`, and `commons.answer` have `readOnlyHint` true and `destructiveHint` false. `commons.handoff` has both hints false. Its description says leave notes and return an id and token. `commons.ask` and `commons.answer` say they prepare an unsigned request to post or answer. This run did not call them, so it did not observe a write.

LIVE. GET with `Accept: */*` returned HTTP 406 and JSON-RPC error `-32000`, message `Not Acceptable: Client must accept text/event-stream`. GET with `Accept: text/event-stream` and `MCP-Protocol-Version: 2025-11-25` returned no HTTP status within 8 seconds and 0 bytes. POST `initialize` and `tools/list` were HTTP 200 `application/json`. OAuth well-known URLs on `api.neomorphic.io`, including the `commons/mcp` path, returned HTTP 404. The neomorphic.io and api.neomorphic.io bazaar searches returned 0 resources.

FILE_ON_MAIN. `.mcp.json` on `origin/main` points `neomorphic-commons` at this URL.

DEMAND. The standalone GET is SSE or HTTP 405. Both-false fails the hint rule. No-auth is allowed for public data.

insufficient-evidence. The SSE GET timeout does not prove the eventual status code.

Engineer change: answer the SSE GET with `text/event-stream` or with HTTP 405, and do it within a client timeout. Set `destructiveHint` true on `commons.handoff` if it stores a note. Keep `readOnlyHint` true on `commons.ask` and `commons.answer` only if they return an unsigned request and store nothing. Bazaar indexing is a separate task: this URL is not in the searches in G5.

### G14. The lab doctor URL is not an MCP initialize endpoint

Evidence class: LIVE

LIVE. `https://api.neomorphic.io/api/lab/v1/doctor` GET returned HTTP 200 JSON with keys `endpoints`, `experiment`, `mounted`, and `schema`. POST `initialize` returned HTTP 400 `application/problem+json`, title `Unsupported protocol surface`, detail `Field "surface" must be one of: x402, mcp, a2a.` There was no JSON-RPC message and no tool list. OPTIONS `Allow` is `GET, HEAD, POST`.

source_claim. `https://api.neomorphic.io/api/lab/v1/doctor/mcp.json` returned HTTP 200, `endpointUrl` `https://api.neomorphic.io/api/lab/v1/doctor`, `protocolVersions` `2025-11-25` and `2025-06-18`, and declared tool `diagnose_protocol_payload`. That tool was not returned by `tools/list`, because initialize did not succeed.

FILE_ON_MAIN. `experiments/distribution-activation-v1/pilot-manifests/neomorphic-commons-server.json` on `origin/main` sets the remote to the doctor URL. `.mcp.json` sets a different remote, `https://api.neomorphic.io/commons/mcp`, which did initialize.

LIVE. `validate_endpoint` on the doctor URL returned `valid` false and status 200. OAuth well-known URLs for the doctor path returned HTTP 404.

Engineer change: do not submit the doctor URL as a Claude Streamable HTTP connector and do not use it as the bazaar MCP resource. Point the connector at `https://api.neomorphic.io/commons/mcp`, which completes `initialize`. If `mcp.json` remains published, its `endpointUrl` has to accept JSON-RPC `initialize` or the document should stop listing protocol versions and a tool.

## Insufficient evidence

insufficient-evidence. Merchant `tools/call` was not sent. This run does not show whether an ein.llc, SameDayDesk, or commons tool returns an MCP `extensions.bazaar` payment challenge.

insufficient-evidence. The `type=mcp` query string still returned four `http` rows for samedaydesk.com. That shows the response content. It does not, by itself, show that the server ignores `type` on every query.

insufficient-evidence. The commons SSE GET produced no status code within 8 seconds.

insufficient-evidence. `commons.ask` and `commons.answer` describe an unsigned write. The run did not call them, so it does not show a stored post.

insufficient-evidence. Quality integers on the four catalog rows were not copied. They are not used as demand or revenue.

insufficient-evidence. This audit did not unpaid-GET the 23 well-known x402 paths that were outside the four search hits. Their 402 bodies are not in the receipt.

## File anchors

FILE_ON_MAIN paths checked with `git cat-file -e origin/main:<path>` during the probe, all present: `.mcp.json`, `plugins/samedaydesk-antigravity/mcp_config.json`, `plugins/samedaydesk-antigravity/README.md`, `plugins/samedaydesk-antigravity/skills/samedaydesk-remote-mcp/SKILL.md`, and the three pilot manifests under `experiments/distribution-activation-v1/pilot-manifests/`. The 2026-12-03 `checkedAt` values inside those manifests are not this run's statuses.
