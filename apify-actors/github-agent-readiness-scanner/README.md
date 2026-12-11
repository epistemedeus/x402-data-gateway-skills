## What does GitHub Agent Readiness Scanner do?

**GitHub Agent Readiness Scanner** reads public GitHub repository metadata and a short list of root and `.well-known` files. It returns a 0 to 100 readiness score, the agent surfaces it found, and one published SameDayDesk repair when a check fails.

Open it from an MCP client at https://mcp.apify.com/?tools=epistemedeus/github-agent-readiness-scanner. The `tools` query replaces the default tool set. The tool name is `epistemedeus--github-agent-readiness-scanner`. Send `repo` as one `owner/repo` string, or `repos` as a list. With neither set, the run scans epistemedeus/mcp-wire-check.

It looks for `AGENTS.md`, `CLAUDE.md`, and `SKILL.md`. It looks for MCP server manifests `server.json`, `glama.json`, and `smithery.yaml`. It measures `llms.txt` and flags `llms_txt_oversized` when that file is over 100,000 bytes. It looks for agent discovery files under `/.well-known/`: `ai-catalog.json`, `agent-card.json`, `agent.json`, `mcp.json`, `agent-registration.json`, and `ai-plugin.json`.

It also flags a root `ai-plugin.json` as GPT Action migration risk, checks SPDX license data, and reports secret-shaped text by pattern name. It does not print secret values, tokens, or private keys. A finding says `aws_access_key_id` in `.env`, not the key itself. It does not open pull requests or push commits.

Every saved row links to the Wire Check lab at [neomorphic.io/lab/wire-check](https://neomorphic.io/lab/wire-check), the GitHub Action at [epistemedeus/mcp-wire-check](https://github.com/epistemedeus/mcp-wire-check), and the published repair catalog at [samedaydesk.com/discovery/wire-repair-catalog.json](https://samedaydesk.com/discovery/wire-repair-catalog.json). Prices below are copied from that catalog. This Actor does not invent a repair price.

For a human to add the missing file or shrink `llms.txt`, start at [SameDayDesk](https://samedaydesk.com).

## Why use GitHub Agent Readiness Scanner?

DevRel, security, and agent-index teams need a repeatable pass over a list of repos: can an agent find this project, is `llms.txt` too large for a context window, is a sunset GPT Action manifest still published, and did a secret-shaped string land in a small text file?

- Accepts `owner/repo` or a GitHub URL, up to 100 repositories.
- One billable event, `repo-scanned`, at $0.005. No start fee.
- Detects `AGENTS.md`, `CLAUDE.md`, `SKILL.md`, `llms.txt`, `context7.json`, `server.json`, `glama.json`, and `smithery.yaml`.
- Flags `llms.txt` over 100,000 bytes as `llms_txt_oversized`. A file of exactly 100,000 bytes passes. A missing file does not fail this check.
- Flags `ai-plugin.json` and `.well-known/ai-plugin.json` as GPT Action migration risk.
- Checks SPDX license data and wildcard dependency versions in `package.json`.
- Optional GitHub token, stored as a secret input, for higher rate limits. The token is sent only to `api.github.com`.
- MCP clients call it at `https://mcp.apify.com/?tools=epistemedeus/github-agent-readiness-scanner`. That `tools` query replaces the default tool set.

## What data can the scanner return?

| Field | Type | What it is |
| --- | --- | --- |
| `score` | number | 0 to 100 readiness score. |
| `grade` | string | A, B, C, D, or F. |
| `surfaces` | object | Which agent files were present and valid, including `AGENTS.md`, `CLAUDE.md`, MCP manifests, and `/.well-known/`. |
| `checks.llmsTxtOversized` | object | `llms_txt_oversized`: byte size of `llms.txt` against the 100,000 byte budget. |
| `gptActionMigrationRisk` | string | `high` when an ai-plugin manifest is present, otherwise `none`. |
| `securityAlerts` | array | `{ path, kind }` only. The matched text is not stored. |
| `hygiene.secretFilenames` | array | Root files such as `.env` or `id_rsa`. |
| `hygiene.wildcardDependencies` | array | Package names pinned to `*`, `latest`, or an empty version. |
| `stars`, `forks`, `pushedAt`, `license` | mixed | Repository metadata from the GitHub API. |
| `fixes` | array | Short actions, one sentence each, with a checkout URL when a published repair applies. |
| `repairUsd` | number | The highest failing repair price: 149, 249, or 349. Empty when nothing failed. |
| `repairOffer` | string | Published offer id, or `keep_it_working` when nothing failed. |
| `repairCheckoutUrl` | string | Checkout URL copied from the published catalog. |
| `wireCheckUrl` | string | `https://neomorphic.io/lab/wire-check`. |
| `mcpWireCheckUrl` | string | `https://github.com/epistemedeus/mcp-wire-check`. |

Points: any one of `server.json`, `glama.json`, or `smithery.yaml` is 20. `SKILL.md` is 15. `llms.txt` is 10. Valid `context7.json` is 10. No GPT Action manifest is 15. A license is 10. No secret alert is 10. `package.json` with no wildcard versions is 10. An HTTP 200 `llms.txt` over 100,000 bytes then subtracts 15, and the score does not go below 0. `AGENTS.md` and `CLAUDE.md` are reported. They do not add or remove points, because the published catalog has no separate SKU for those two files.

The GitHub `size` field is the byte count. When `size` is missing, the scanner counts the decoded file bytes. Files over 200 KB are not secret-scanned. A `llms.txt` larger than that is still measured from `size`, so `llms_txt_oversized` still fires.

Repair prices follow the published SameDayDesk catalog. The Apify charge is not one of these prices. The Apify charge is $0.005 per scanned repository.

| Finding | Published repair | Price | Checkout |
| --- | --- | --- | --- |
| `llms.txt` over 100,000 bytes | One line for your customers' AI | $249 | https://samedaydesk.com/care/buy?offer=agent_front_door |
| No `server.json`, `glama.json`, or `smithery.yaml` | One line for your customers' AI | $249 | https://samedaydesk.com/care/buy?offer=agent_front_door |
| No `.well-known/ai-catalog.json` | One line for your customers' AI | $249 | https://samedaydesk.com/care/buy?offer=agent_front_door |
| No `.well-known/agent-card.json` and no `.well-known/agent.json` | Hand one job to AI | $149 | https://samedaydesk.com/checkout?offer=agent_workflow |
| `ai-plugin.json` still in the repo | Put your app inside ChatGPT and Claude | $349 | https://samedaydesk.com/checkout?offer=agent_mcp_server |
| None of those findings | Keep it working | $100 a month | https://samedaydesk.com/care/buy?offer=keep_it_working |

When several checks fail, `repairUsd` is the highest of those prices. A repository with none of those findings names Keep it working at $100 a month, and `repairUsd` stays empty. A missing `AGENTS.md` still adds a fix sentence and does not add a price. `.well-known/agent-registration.json` and `.well-known/mcp.json` are recorded and do not add a price.

## How to scan a GitHub repo for agent readiness

1. Paste one repository into **Repository**, or several into **Repositories**. `owner/repo` and `https://github.com/owner/repo` both work. Press Start with no edits to scan epistemedeus/mcp-wire-check.
2. Add a GitHub token only if you will scan private repos or more repos than the anonymous rate limit allows. Use a fine-grained token with contents read access.
3. Run the Actor. Sort by score or by repair price.
4. Open `fixes` on the rows you own. Use the checkout link on that row, or re-check the public host at the lab.
5. Download the dataset in JSON, HTML, CSV, or Excel.

You can download the dataset in various formats such as JSON, HTML, CSV, or Excel.

## How much does a repository scan cost?

Pricing is one pay-per-event charge.

| Event | Price | When it is charged |
| --- | --- | --- |
| `repo-scanned` | $0.005 | Once for each repository whose GitHub record was read and saved |
| `actor-start` | Not configured | Absent. A $0 price would not turn this event off |
| `apify-actor-start` | Not configured | Absent. A saved run is not billed for starting |
| `apify-default-dataset-item` | Not configured | Absent. A saved row is not billed a second time |

- **Repository scanned:** $0.005 per repository written as a completed scan. That is the only billable event.
- **Not charged:** `actor-start`, `apify-actor-start`, and `apify-default-dataset-item`. Those events are omitted so a saved repository is not billed twice and an empty run is not billed for starting.

1,000 scanned repositories cost $5.00. A 20-repository list costs $0.10. A line that is not `owner/repo` or a GitHub URL is recorded as `invalid_repo` with `charged` set to false and is not billed. A repository GitHub returns as 404 is charged, because the API call ran. Empty run, no charge: if zero repositories are scanned, the total stays at $0 and the run does not succeed.

Set the run's maximum charge to at least $0.005 if you want one repository. Apify stops the run at your cap. This Actor checks that cap before it bills another repository. A cap below one repository saves nothing billable, charges $0, and does not succeed.

## No Apify account? Call directly via x402 or $5 prepaid pack

One public page, without an Apify login, or a done-for-you repair:

- Try a short sample: https://agents.samedaydesk.com/try/read
- $5 prepaid pack for 100 reads: https://agents.samedaydesk.com/credits/pack-100
- SameDayDesk repair: https://samedaydesk.com
- Wire Check lab: https://neomorphic.io/lab/wire-check
- MCP wire check action: https://github.com/epistemedeus/mcp-wire-check

## Input

See the input tab for full configuration options.

`repo` is one repository. `repos` accepts up to 100. Duplicate owner/repo pairs are scanned once. If you leave both empty, the run scans epistemedeus/mcp-wire-check. `githubToken` is optional and marked secret in the input form.

Example input:

```json
{
  "repo": "epistemedeus/mcp-wire-check",
  "repos": ["https://github.com/epistemedeus/x402-data-gateway-skills"],
  "githubToken": ""
}
```

Leave the token blank in shared examples. Put a real token only in the secret field of a private run.

## Output

Example output, shortened. The `llms.txt` in this example is over the 100,000 byte budget. The row also has no `.well-known/ai-catalog.json`, so both findings use the same published $249 repair and `repairUsd` stays 249.

```json
{
  "repo": "acme/docs",
  "url": "https://github.com/acme/docs",
  "score": 65,
  "grade": "C",
  "surfaces": {
    "agentsMd": false,
    "claudeMd": true,
    "serverJson": true,
    "glamaJson": false,
    "smitheryYaml": false,
    "llmsTxt": true,
    "llmsTxtOversized": true
  },
  "checks": {
    "llmsTxtOversized": {
      "id": "llms_txt_oversized",
      "pass": false,
      "byteLength": 135734,
      "detail": "context-bloat: 135,734 bytes > 100,000 byte budget."
    }
  },
  "wireCheckUrl": "https://neomorphic.io/lab/wire-check",
  "mcpWireCheckUrl": "https://github.com/epistemedeus/mcp-wire-check",
  "repairUsd": 249,
  "repairName": "One line for your customers' AI",
  "repairOffer": "agent_front_door",
  "repairCheckoutUrl": "https://samedaydesk.com/care/buy?offer=agent_front_door",
  "charged": true,
  "error": null
}
```

That row is an example shape. It is not a claim about a live repository. 135,734 is a byte count used to show the check. It is not a price.

## MCP

Point an MCP client at this Actor. The `tools` query replaces the default tool set.

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com/?tools=epistemedeus/github-agent-readiness-scanner"
    }
  }
}
```

Pass the GitHub token as the Actor input `githubToken`, not as a second header you invent. Your Apify token still authenticates the MCP call the way `mcp.apify.com` documents.

## Tips

- Anonymous GitHub API access is enough for a short public list. Add a token before a large batch so a 403 rate limit does not stop the run early.
- The scanner reads root files and the `.well-known` paths named above. It does not clone the repo and it does not search git history.
- Files over 200 KB are skipped for secret text. `llms.txt` is still sized from the GitHub `size` field, including files above 100,000 bytes.
- Pattern hits covered here are AWS access key IDs, private key blocks, Stripe live secrets, GitHub tokens, and Slack tokens. A clean scan is not a full secret audit.
- Keep `llms.txt` as a compact index under 100 KB, with an index in the first 80,000 characters, and put the long form at `llms-full.txt`.

## FAQ, disclaimers, and support

The Actor calls the public GitHub API for repositories you name. Respect GitHub's terms and the rate limit. Do not use it to collect personal data from commit authors. Security alerts describe a pattern in a file. They are not proof of a live credential, and they are not a penetration test.

Common misses:

- `llms.txt` over 100,000 bytes. That is `llms_txt_oversized` and the $249 discovery repair (`agent_front_door`). A file of 100,000 bytes passes. A missing file stays on the presence note and does not add this price.
- No MCP manifest at `server.json`, `glama.json`, or `smithery.yaml`. That is the same $249 repair.
- No `.well-known/ai-catalog.json`. That is the same $249 repair.
- No `.well-known/agent-card.json` and no `.well-known/agent.json`. That is the $149 repair (`agent_workflow`).
- `ai-plugin.json` is still in the repo. That is the $349 repair (`agent_mcp_server`). Move the integration to a remote MCP server and `server.json`.
- No `AGENTS.md` and no `CLAUDE.md`. The fix names both files and links the lab and `epistemedeus/mcp-wire-check`. It does not add a dollar amount.

If a row says `rate_limited`, wait for the GitHub window or rerun with a token. The Actor stops the rest of the list so it does not keep calling GitHub after a limit it already hit. Repositories already scanned stay billed. Repositories not reached are not billed.

Questions belong on the Issues tab. API runs use the API tab. For help landing the files on a repository you own, use [samedaydesk.com](https://samedaydesk.com). Re-check a public host at [neomorphic.io/lab/wire-check](https://neomorphic.io/lab/wire-check). The GitHub Action is [epistemedeus/mcp-wire-check](https://github.com/epistemedeus/mcp-wire-check). Contact: contact@neomorphic.io.
