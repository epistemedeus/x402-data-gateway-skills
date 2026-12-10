# Top-40 catalog and registry audit

Role: Top-40-Catalog-Registry-Audit.

Date of fetches: 2026-12-10. First recorded HTTP Date header: Thu, 10 Dec 2026 10:43:56 GMT.

User-Agent: `CatalogRegistryAudit/1.0 (+https://github.com/epistemedeus/x402-data-gateway-skills; contact@neomorphic.io)`.

This file and `census.json` are the handoff for Graph & Hyros Engineer and Adversarial QA Auditor. Every finding in `census.json` carries an evidence class: LIVE, or insufficient-evidence. source_claim is used only for other sites' own lists of directories, which were not treated as a ranking. No FILE_ON_MAIN, PR-FILE, ADMIT-ONLY, or DEMAND label was needed for a directory fact in this run. Counts, schemas, and listing results below are the ones the fetches returned. They are not estimates.

## What "top 40" means here

A ranked top 40 was not established. That gap is labeled insufficient-evidence.

Two public lists were fetched as discovery aids only:

- `https://blastra.io/directories/mcp-directories.json` returned a `directories` array of 64 entries (source_claim of that file).
- `https://agent-tools.cloud/about` says its index is merged from 40 public directories and prints source names (source_claim of that page).

This census fully records 40 real directories and repos. The first eight are the ones named in the task: Glama, Smithery, PulseMCP, mcp.so, modelcontextprotocol/servers, punkpeye/awesome-mcp-servers, coinbase/x402, and the Claude Connectors Directory. The other 32 are public MCP, skill, x402, Action, A2A, and connector surfaces that returned an HTTP status in this run. The order in `census.json` is that selection order. It is not a popularity rank.

36 of the 40 primary URLs returned first-hop HTTP 200. The other four first-hop statuses are Smithery 308, skills.sh 308, chatgpt.com/apps 301, and claude.ai/directory 403. Followed responses are in each row.

63 further URLs were status-checked only. Their submission format, metadata schema, and five-name listing check are insufficient-evidence. They are in `additional_urls_status_only`. That list mixes homepages, raw files, and search URLs. It is not 63 more finished directory audits.

cursor.directory and mcpmarket.com returned HTTP 429 (Vercel checkpoint). They are in the status-only list because the listing body was not readable.

## How a row was judged

- HTTP status is the status with redirects not followed (`first_status`) plus the status after redirects (`followed_status`).
- A listing is `yes` only when a fetched body names that string in a record, path, or remote URL.
- A listing is `no` only when the fetched catalog file or search response is the catalog (or a complete search page) and the string is absent. A JavaScript shell is not a negative search.
- `x402-doctor` hits in this run are other publishers. None of the captured remotes is `neomorphic.io`.
- skills.sh install counts are the numbers the page displayed. This audit does not turn them into revenue.

## The eight named targets

| Directory | First HTTP status | Submission format that was fetched | Five names |
| --- | --- | --- | --- |
| glama.ai/mcp/servers | 200 | JSON Schemas for `maintainers` and for `claim` / legacy `maintainers` | `gpt-action-to-mcp` path returns 200 as gpt-action-mcp-demo by brasspage. The other four were not confirmed. |
| smithery.ai | 308 to www, then 200 | `/new` is 404. `/future` says the proxy shut down on 31 October 2026 and the public directory remains, powered by Arcade. | None of the five strings are in the fetched `/servers` HTML, which says 215 servers. |
| pulsemcp.com | 200 | `/submit` is 200 and says submissions are paused. It points publishers at the Official MCP Registry. | Listing search was not available. `/api/servers` returned 404. |
| mcp.so | 200 | `/submit` is 200. Fields seen: type, Repository URL, Name, and a $69 paid option whose text says publish immediately without review. | Listing search was not available. `/api/search` returned 404. |
| modelcontextprotocol/servers | 200 | README points at the Official MCP Registry. CONTRIBUTING.md says issues, not pull requests, for outside contributors. | None of the five strings are in README.md. |
| punkpeye/awesome-mcp-servers | 200 | Pull request to README.md. Public GitHub repo required. Remote-only servers are out of scope. A Glama backlink is required. | None of the five strings are in README.md (1787431 characters). |
| coinbase/x402 | 200 | Not a service directory. README says the repo moved to x402-foundation/x402 and this repo is a development fork. `x402.org/ecosystem` returned 404. | None of the five strings are in either README. |
| Claude Connectors Directory | 403 on claude.ai/directory | Docs at claude.com returned 200. Submit in the signed-in portal at claude.ai/directory/manage as an MCP connector. | The directory UI was not readable. The docs do not contain the five strings. |

## Where the five names are listed

`yes` means the fetched record contains that string. It does not mean the neomorphic shim is the publisher when the row says otherwise.

### ein.llc

- Official MCP Registry: bare search count 0. Namespace search `io.github.epistemedeus/ein-llc` returned count 5. The first row is version `2026.09.24`, `isLatest` false, remote `https://ein.llc/mcp`. The cursor text included version `2026.12.3`. Not every version body was stored.
- Agenstry search: count 25. First result id `ein.llc`, kind a2a, name EIN.LLC.
- skills.sh search `q=ein.llc`: count 1, id `epistemedeus/ein-llc-skill/ein-llc-activation-continuation`, installs 1. The id uses `ein-llc`, not the domain spelling. The response also echoes the query.
- CDP discovery search: 0 resources, `partialResults` false.
- agent-tools.cloud search: count 4, and the names returned were other projects (All AI LLC and 2s.io), not ein.llc.

### samedaydesk.com

- Official MCP Registry: bare search count 0. Search `com.samedaydesk` returned count 1: `com.samedaydesk/task-evidence`, version 1.2.0, websiteUrl `https://samedaydesk.com`, remote `https://samedaydesk.com/mcp`, status active, publishedAt `2026-10-10T11:03:41.415815Z`.
- Agenstry search: count 7. First result id `samedaydesk.com`, name SameDayDesk.
- CDP `GET /v2/x402/discovery/search?query=samedaydesk.com`: HTTP 200, searchMethod hybrid, `partialResults` false, 4 resources, serviceName SameDayDesk, all on `https://agents.samedaydesk.com` (`/chain/transaction-receipt`, `/commerce/payment-offer-preflight`, `/distribution/agent-surface-budget-audit`, `/commerce/contract-qualified-search`).
- skills.sh search `q=samedaydesk.com`: count 0. A different query `q=samedaydesk` returned `samedaydesk-machine-commerce` (installs 1) plus one other skill. The pack page `skills.sh/epistemedeus/x402-data-gateway-skills` returned HTTP 200 and displayed 17 skills and 17 total installs. Those displayed counts are page text, not a revenue figure.
- Agentic Market homepage Markdown does not contain the string. The CDP search above is a different surface.

### neomorphic.io

- Official MCP Registry: bare search count 0. Search `io.github.epistemedeus/neomorphic-commons` returned count 1: title Neomorphic Commons, version 1.0.0, websiteUrl `https://neomorphic.io/commons/`, remote `https://api.neomorphic.io/commons/mcp`, status active, publishedAt `2026-12-03T10:41:42.619366Z`.
- Agenstry search: count 1, id `neomorphic.io`, name Neomorphic House.
- CDP discovery search: 0 resources, `partialResults` false.
- skills.sh search `q=neomorphic.io`: count 0.
- agent-tools.cloud search: count 0.

### x402-doctor

These are listings of that name by other hosts. None of the remotes captured here is `neomorphic.io`.

- Official MCP Registry, `version=latest`: count 2, both `isLatest` true. `com.twelvepermissions/x402-doctor` 1.0.0 at `https://x402-doctor.tsharpe.workers.dev/mcp`. `io.github.Fizzl13/x402-doctor` 1.0.3 at `https://x402-doctor.fizzl.eu/mcp`.
- Agenstry: count 8. First id `x402-doctor.fizzl.eu`.
- Agentic Market homepage Markdown includes a row for `x402-doctor.fizzl.eu`.
- CDP discovery search: 15 resources, `partialResults` false. First URLs include fizzl.eu, maxwellinternational.ai, doctor.x402.nodeventures.io, and doctor.promoclube.online.
- agent-tools.cloud search: count 20. The head includes fizzl.eu, toolmint, nodeventures, and other doctor hosts.
- skills.sh search: count 0.

### gpt-action-to-mcp

- Glama: `https://glama.ai/mcp/servers/brasspage/gpt-action-to-mcp` returned HTTP 200. Visible name is gpt-action-mcp-demo by brasspage. The page says there is no deployable release on Glama.
- Agenstry: count 1, id `glama:brasspage/gpt-action-to-mcp`, description "Metadata-only Glama MCP server."
- Official MCP Registry search: count 0.
- skills.sh search: count 0.
- CDP discovery search: 2 resources, and the response body does not contain the string `gpt-action-to-mcp`.
- agent-tools.cloud search: count 5, and none of those five names is `gpt-action-to-mcp`.

## Metadata schemas that were actually fetched

Official MCP Registry server.json, HTTP 200, 22090 bytes, sha256 `3fba09590c99f61735d234822279f4223fab9e300c0a81e81c91ab62a4114de0`:

- URL: `https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json`
- Root `$ref` is `#/definitions/ServerDetail`.
- ServerDetail required: `name`, `description`, `version`.
- ServerDetail properties: `$schema`, `_meta`, `description`, `icons`, `name`, `packages`, `remotes`, `repository`, `title`, `version`, `websiteUrl`.
- Repository required: `url`, `source`.
- Package required: `registryType`, `identifier`, `transport`.
- Remote transport is Streamable HTTP (`type` `streamable-http`) or SSE (`type` `sse`). Each requires `type` and `url`.

Glama `server.json`, HTTP 200, 345 bytes, sha256 `7f652273293b658bcf9156646745c3aa9c42edcbd179ee126361e462814f1508`. Required: `maintainers` (GitHub usernames).

Glama `connector.json`, HTTP 200, 1310 bytes, sha256 `469ff38baa8f68f548ed460a1b24b2f43b37d5f403d034cb1d322094612a5373`. `anyOf` requires `claim` or `maintainers`. `claim` matches `glama_claim_` plus 32 characters from the class `A-Za-z0-9_-`. `maintainers` is deprecated email objects. No real claim token was read or written.

Claude connector listing fields from `https://claude.com/docs/connectors/building/submission.md` (HTTP 200, 14747 bytes): server name up to 100 characters, one-liner up to 200, description up to 2000, 1 to 5 categories, documentation URL, privacy policy URL, support contact, icon, permanent slug, plus connection URL, tool annotations (`title` and `readOnlyHint` or `destructiveHint`), company, authentication, data handling, and seven compliance acknowledgments.

Agent Skills frontmatter from `https://agentskills.io/specification` (HTTP 200): required `name` (1-64, lowercase, numbers, hyphens, must match the directory) and `description` (1-1024). Optional `license`, `compatibility` (max 500), `metadata` (string map), and experimental `allowed-tools`.

skills.sh search records observed with fields `id`, `source`, `skillId`, `name`, `installs`.

CDP discovery search response keys: `partialResults`, `resources`, `searchMethod`, `x402Version`, `meta`. Resource keys observed: `accepts`, `description`, `extensions`, `lastUpdated`, `quality`, `resource`, `serviceName`, `tags`. The list URL `.../discovery/resources?query=` ignored the query and repeated the same first items. The search URL `.../discovery/search?query=` honored it.

x402 bazaar extension, HTTP 200 from `x402-foundation/x402` `specs/extensions/bazaar.md`: `extensions.bazaar.info` plus `extensions.bazaar.schema`. `info.input.type` `http` is the HTTP case.

Form fields, not JSON Schema, were read for mcp.so, mcpservers.org, MCP.Directory, Cline's issue template, TensorBlock's issue template, Docker's example `server.yaml` (the schema file URLs returned 404), punkpeye CONTRIBUTING line shape, and jaw9c's table columns Name, Category, URL, Authentication, Maintainer.

Rows whose schema was not recovered are marked insufficient-evidence in `census.json`. That includes Smithery's current publish schema, LobeHub, Cursor Marketplace publish fields (the page returned 200 and the stripped text was navigation), x402scan's register form (title Add API, fields not in the stripped HTML), ModelScope (JavaScript shell), Gemini CLI extensions (body hit the read cap), and the ChatGPT plugin ZIP manifest.

## Submission formats in one pass

- Official MCP Registry: `mcp-publisher` from the server's own project. A pull request to the registry repo does not publish a server. The quickstart says the registry is in preview.
- Glama: the two schemas above. The public list API returned HTTP 401 and asked for an API key. No key was created.
- PulseMCP: paused. No new server or client submissions, and no listing edits.
- mcp.so: web form, Repository URL and Name, paid path $69.
- mcpservers.org: web form. Free $0, review within 2 weeks. Premium $39 one-time, review within 24 hours.
- MCP.Directory: required GitHub repository URL. Optional npm, PyPI, description, email. Page says review within 24 hours.
- awesome-mcp-servers: pull request, one README line, Glama backlink, installable GitHub repo.
- awesome-remote (punkpeye): pull request, public URL that answers MCP initialize, Glama connector badge.
- Docker MCP registry: pull request with `servers/<name>/server.yaml`.
- Cline: GitHub issue. Required repo URL, 400x400 PNG, and an install-test checkbox.
- TensorBlock: pull request or issue. Required server name, project URL, category, and a what-it-does field. README says 7747 unique links. That is the README's figure.
- Claude Connectors Directory: signed-in portal, remote HTTPS, paid plan. Directory URL itself returned 403.
- ChatGPT apps: docs say upload a plugin ZIP. The apps page is an HTTP 200 shell after a 301.
- skills.sh: `npx skills add <owner/repo>`. No separate publisher form was on the homepage.
- ClawHub docs: `clawhub skill publish` with slug, name, and optional owner, then a pending security check.
- Agentic Market and CDP discovery: no listing form. A settled CDP Facilitator payment indexes the route. Seller doc: `https://docs.cdp.coinbase.com/x402/seller/get-discovered.md` HTTP 200.
- coinbase/x402: protocol fork, not a directory. Canonical repo named in the README: `x402-foundation/x402`.
- Agenstry: search API and a claim account URL. Homepage figures, which are the page's own: 12379 A2A agents and 296825 MCP servers.
- brick.blue: crawler registry. POST `/agents` queues an origin and the page says it returns 202. That POST was not sent.
- a2a-protocol.org and a2aproject/A2A: protocol and spec, not a submission directory. `github.com/google/A2A` followed to `a2aproject/A2A`. Spec file names latest released version 1.0.0.

## Gaps an auditor should not paper over

- Ranking is insufficient-evidence. The number 40 is the number of directories given full rows, not a measured top-40 cut.
- 63 extra URLs have status only.
- Client-rendered sites (LobeHub, Cursor publish, ModelScope, parts of A2A registries, Gemini extensions, mcpHQ) do not support a confident negative listing check.
- PulseMCP, mcp.so, x402scan, OpenTools, and AIBase (`/submit` returned HTTP 500) do not have a completed five-name search.
- The Glama list API was not used. It returned 401. No API key was minted.
- Registry bare-domain search returning count 0 does not mean the remote URL is absent. The namespace searches above are the positive evidence.
- Displayed skills.sh install counts stay page text.

## Files

- `census.json`: 40 directory rows plus status-only URLs.
- `evidence/noredir.json`: first-hop statuses.
- `evidence/phase1-http.jsonl`: followed statuses for the probe list.
- `evidence/searches.json`: search and schema-doc response summaries.
- `evidence/listing-focus.json`: registry names and search heads for the five needles.

Raw HTML bodies were not committed.
