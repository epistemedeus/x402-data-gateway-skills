# Glama and awesome-mcp-servers

Contact: contact@neomorphic.io

Status: specified and dry-run. Nothing in this file was submitted. No POST was sent. No pull request was opened.

This pack has six free directories. This file is directories 1, 2, and 3.

| # | Directory | Surface | This file |
| --- | --- | --- | --- |
| 1 | Glama source servers | Add MCP Server on `https://glama.ai/mcp/servers` | payload below, not submitted |
| 2 | Glama hosted connectors | Add Server, Hosted endpoint tab, on the connectors page | payload below, not submitted |
| 3 | awesome-mcp-servers | pull request to `punkpeye/awesome-mcp-servers` | template below, not opened |
| 4 | A2A Cards | `a2acards.com` issue form | see `A2A-DIRECTORY-AND-CLAWHUB.md` |
| 5 | ClawHub | `clawhub skill publish --dry-run` | see `A2A-DIRECTORY-AND-CLAWHUB.md` |
| 6 | skills.sh | `SKILLS-SH-SEED-DRYRUN.sh` | dry-run unless `--execute-qa-seed` |

Field labels for directories 1 and 2 are the labels on the public Glama FAQ (https://glama.ai/mcp/faq) read for this pack. Glama does not publish a JSON schema for those two forms in that FAQ. The payloads use the FAQ labels. They are not a guess at hidden API keys.

## 1. Glama source server payload

FAQ text, rewritten here in ASCII: on the servers page, click Add MCP Server and fill in the GitHub repository URL, a display name, and a short description. A `glama.json` at the repository root only names GitHub usernames under `maintainers`. The maintained template already in this repository is `templates/mcp-registry/glama.json`:

```json
{
  "$schema": "https://glama.ai/mcp/schemas/server.json",
  "maintainers": ["YOUR-GITHUB-USERNAME"]
}
```

`YOUR-GITHUB-USERNAME` is still the placeholder from that template. This pack does not invent a username and does not invent a `glama_claim_` token.

Payload a human would type. `submitted` is false.

```yaml
form: Add MCP Server
page: https://glama.ai/mcp/servers
github_repository_url: https://github.com/epistemedeus/x402-data-gateway-skills
display_name: x402 data gateway skills
short_description: MIT checkers for unpaid x402, MCP, and A2A reads. This repository does not start an MCP server.
submitted: false
```

Do not submit this payload. Glama health-checks a source server by starting it and listing tools. `epistemedeus/x402-data-gateway-skills` at main `0c310e8d859ba4e35f5c376c1c8a602bedd95b0e` is a checkers and skills repository. It has no MCP server entrypoint and no root Dockerfile for that entrypoint. A failed build would hide the server from search. This pack does not add a Dockerfile.

## 2. Glama hosted connector payloads

FAQ text, rewritten here in ASCII: connectors are remote MCP servers that already have a public endpoint. On the connectors page, click Add Server, use the Hosted endpoint tab, and provide a name, a short description, and the server URL. The URL must be HTTPS and speak the streamable-http transport. Submissions are reviewed. This pack does not submit them.

The URLs below are the `remotes` or `url` values inside the mcp.json bodies whose SHA-256 matches Cold-Agent Funnel v3 (commit `52eedb8f8717c0ecf6b91557068e232990b586c2`). This pack re-read those two URLs with GET and the hashes matched. It did not POST an MCP initialize.

| Well-known file | Funnel status | Bytes | SHA-256 | Declared remote |
| --- | ---: | ---: | --- | --- |
| `https://samedaydesk.com/.well-known/mcp.json` | 200 | 588 | `003dd67df459d7a681fc8dd8735c6034e63e0620261ea273235bde96c8d59f90` | `https://samedaydesk.com/mcp` (`streamable-http` in that JSON) |
| `https://ein.llc/.well-known/mcp.json` | 200 | 969 | `84156ad50d343d870663f8681778bc3b52227350d25a5dbb2d51ad23a78e5b8c` | `https://ein.llc/mcp` (`streamable-http` in that JSON) |

Funnel p6 also recorded `GET https://ein.llc/mcp` as HTTP 405, 697 bytes, SHA-256 `a8fe9e243be08ab530902a1792bc97a2150e75092dcf3cea3cb950de79ab547d`, Allow POST. A 405 on GET is not an initialize result. This pack does not POST that URL.

```yaml
form: Add Server
tab: Hosted endpoint
page: https://glama.ai/mcp/connectors
name: SameDayDesk agent tools
short_description: Remote MCP endpoint declared by https://samedaydesk.com/.well-known/mcp.json
server_url: https://samedaydesk.com/mcp
transport_declared_in_mcp_json: streamable-http
initialize_posted: false
submitted: false
```

```yaml
form: Add Server
tab: Hosted endpoint
page: https://glama.ai/mcp/connectors
name: EIN.LLC
short_description: Remote MCP endpoint declared by https://ein.llc/.well-known/mcp.json
server_url: https://ein.llc/mcp
transport_declared_in_mcp_json: streamable-http
unpaid_get_status_from_funnel_v3: 405
initialize_posted: false
submitted: false
```

A human can confirm streamable-http in MCP Inspector before either form is sent. This file does not open Inspector and does not send the form.

## 3. awesome-mcp-servers pull request template

Not opened. Target repository: `https://github.com/punkpeye/awesome-mcp-servers`.

The public contributing guide says a pull request must include a backlink to a Glama MCP server listing. The list's check wants a score badge whose URL contains `glama.ai/mcp/servers/` and `/badges/score.svg`. The same guide limits the list to a public GitHub server you install and run. A remote-only URL is outside that scope.

No Glama listing exists for this repository in this pack, so the badge path is the unfilled token `GLAMA_OWNER/GLAMA_REPO`. Do not open the pull request with that token. Do not open it for `epistemedeus/x402-data-gateway-skills` while that repository still does not start an MCP server.

Proposed title:

```text
Add epistemedeus/x402-data-gateway-skills
```

Proposed README line, one server, badge backlink included, not committed to that repository:

```markdown
- [epistemedeus/x402-data-gateway-skills](https://github.com/epistemedeus/x402-data-gateway-skills) [![GLAMA_OWNER/GLAMA_REPO MCP server](https://glama.ai/mcp/servers/GLAMA_OWNER/GLAMA_REPO/badges/score.svg)](https://glama.ai/mcp/servers/GLAMA_OWNER/GLAMA_REPO) - Unpaid local checks for x402 headers, MCP wire responses, and A2A cards.
```

Proposed pull request body:

```text
This pull request template was not opened.

Glama backlink: the badge line uses GLAMA_OWNER/GLAMA_REPO because this pack did not create a Glama listing. Replace that token only after a listing exists. The backlink belongs in the list README line above.

Scope: awesome-mcp-servers is for an installable GitHub server. epistemedeus/x402-data-gateway-skills at 0c310e8d859ba4e35f5c376c1c8a602bedd95b0e does not start an MCP server. Leave this pull request unopened while that remains true.

Contact: contact@neomorphic.io
```

Contact: contact@neomorphic.io
