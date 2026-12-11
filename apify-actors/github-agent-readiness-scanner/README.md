## What does GitHub Agent Readiness Scanner do?

**GitHub Agent Readiness Scanner** reads public GitHub repository metadata and a short list of root files. It returns a 0 to 100 readiness score, the agent surfaces it found, GPT Action migration risk when `ai-plugin.json` is still in the repo, license and package hygiene, and security alerts that name the file and the pattern type.

It does not print secret values, tokens, or private keys. A finding says `aws_access_key_id` in `.env`, not the key itself. It does not open pull requests or push commits.

For a human to add `server.json`, retire a Custom GPT Action, or clean a public leak, start at [SameDayDesk](https://samedaydesk.com). Notes on the surrounding agent stack are at [neomorphic.io](https://neomorphic.io).

## Why use GitHub Agent Readiness Scanner?

DevRel, security, and agent-index teams need a repeatable pass over a list of repos: can an agent find this project, is a sunset GPT Action manifest still published, and did a secret-shaped string land in a small text file?

- Accepts `owner/repo` or a GitHub URL, up to 100 repositories.
- Detects `SKILL.md`, `llms.txt`, `context7.json`, and `server.json`.
- Flags `ai-plugin.json` and `.well-known/ai-plugin.json` as GPT Action migration risk.
- Checks SPDX license data and wildcard dependency versions in `package.json`.
- Optional GitHub token, stored as a secret input, for higher rate limits. The token is sent only to `api.github.com`.
- After publish, MCP clients can call it through `https://mcp.apify.com`.

## What data can the scanner return?

| Field | Type | What it is |
| --- | --- | --- |
| `score` | number | 0 to 100 readiness score. |
| `grade` | string | A, B, C, D, or F. |
| `surfaces` | object | Which agent files were present and valid. |
| `gptActionMigrationRisk` | string | `high` when an ai-plugin manifest is present, otherwise `none`. |
| `securityAlerts` | array | `{ path, kind }` only. The matched text is not stored. |
| `hygiene.secretFilenames` | array | Root files such as `.env` or `id_rsa`. |
| `hygiene.wildcardDependencies` | array | Package names pinned to `*`, `latest`, or an empty version. |
| `stars`, `forks`, `pushedAt`, `license` | mixed | Repository metadata from the GitHub API. |
| `fixes` | array | Short actions, one sentence each. |

Points: `server.json` 20, `SKILL.md` 15, `llms.txt` 10, valid `context7.json` 10, no GPT Action manifest 15, license 10, no secret alert 10, `package.json` with no wildcard versions 10.

## How to scan a GitHub repo for agent readiness

1. Paste repositories into **Repositories**. `owner/repo` and `https://github.com/owner/repo` both work.
2. Add a GitHub token only if you will scan private repos or more repos than the anonymous rate limit allows. Use a fine-grained token with contents read access.
3. Run the Actor. Sort by score or by GPT Action risk.
4. Open `fixes` on the rows you own and apply those file changes.
5. Download the dataset in JSON, HTML, CSV, or Excel.

You can download the dataset in various formats such as JSON, HTML, CSV, or Excel.

## How much does a repository scan cost?

Pricing is pay per event.

- **Actor start:** $0.01, charged once per run.
- **Repository scanned:** $0.015 per repository written to the dataset.

1,000 repositories cost $15.00, plus the $0.01 start. A 20-repo list costs $0.31. A line that is not `owner/repo` or a GitHub URL is recorded as `invalid_repo` and is not charged. A repository GitHub returns as 404 is charged, because the API call ran.

Set the run's maximum charge to at least $0.025 so the start event and one repository both fit. This Actor does not read file contents before the start charge succeeds, and it stops before the next repository when the cap is exhausted.

## Input

See the input tab for full configuration options.

`repos` is required, 100 maximum. Duplicate owner/repo pairs are scanned once. `githubToken` is optional and marked secret in the input form.

Example input:

```json
{
  "repos": ["epistemedeus/x402-data-gateway-skills", "https://github.com/apify/apify-sdk-js"],
  "githubToken": ""
}
```

Leave the token blank in shared examples. Put a real token only in the secret field of a private run.

## Output

Example output:

```json
{
  "repo": "acme/ready",
  "url": "https://github.com/acme/ready",
  "score": 80,
  "grade": "B",
  "stars": 12,
  "forks": 3,
  "pushedAt": "2026-12-01T00:00:00Z",
  "license": "MIT",
  "defaultBranch": "main",
  "private": false,
  "surfaces": {
    "skillMd": true,
    "llmsTxt": true,
    "context7Json": true,
    "context7JsonValid": true,
    "serverJson": true,
    "aiPluginJson": false
  },
  "gptActionMigrationRisk": "none",
  "hygiene": {
    "licensePresent": true,
    "wildcardDependencies": ["left-pad"],
    "secretFilenames": [".env"]
  },
  "securityAlerts": [{ "path": ".env", "kind": "aws_access_key_id" }],
  "fixes": [
    "Remove .env from the repository and rotate any credential that was in it.",
    "Pin left-pad. A wildcard or latest version is not a lock."
  ],
  "charged": true,
  "error": null
}
```

That row is an example shape. It is not a claim about a live repository.

## MCP

After the Actor is public, enable it on Apify's MCP server. Replace the username with the account that owns the Actor.

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com/?tools=YOUR_USERNAME/github-agent-readiness-scanner"
    }
  }
}
```

Pass the GitHub token as the Actor input `githubToken`, not as a second header you invent. Your Apify token still authenticates the MCP call the way `mcp.apify.com` documents.

## Tips

- Anonymous GitHub API access is enough for a short public list. Add a token before a large batch so a 403 rate limit does not stop the run early.
- The scanner reads root files and `.well-known/ai-plugin.json`. It does not clone the repo and it does not search git history.
- Files over 200 KB are skipped and are not secret-scanned. A huge dump can hide a credential this pass will not see.
- Pattern hits covered here are AWS access key IDs, private key blocks, Stripe live secrets, GitHub tokens, and Slack tokens. A clean scan is not a full secret audit.

## FAQ, disclaimers, and support

The Actor calls the public GitHub API for repositories you name. Respect GitHub's terms and the rate limit. Do not use it to collect personal data from commit authors. Security alerts describe a pattern in a file. They are not proof of a live credential, and they are not a penetration test.

`ai-plugin.json` is the old ChatGPT Custom GPT Action manifest. If it is still in the repo, the row is marked high migration risk and the fix tells you to move the integration to a remote MCP server and `server.json`.

If a row says `rate_limited`, wait for the GitHub window or rerun with a token. The Actor stops the rest of the list so it does not keep charging for failures it already knows will repeat.

Questions belong on the Issues tab. API runs use the API tab. For help landing the files on a repository you own, use [samedaydesk.com](https://samedaydesk.com). Related tools are at [neomorphic.io](https://neomorphic.io). Contact: contact@neomorphic.io.
